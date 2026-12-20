"""Persistent WinRT asyncio worker thread and GSMTC media session adapter."""

from __future__ import annotations

import asyncio
import ctypes as ct
import threading
import time
from collections.abc import Coroutine
from concurrent.futures import Future
from datetime import UTC, datetime
from typing import Any, TypeVar

from ..core.models import MediaSnapshot

T = TypeVar("T")


class WinRtAsyncWorker:
    """Dedicated background thread hosting a persistent asyncio event loop for WinRT calls."""

    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._ready = threading.Event()
        self._thread = threading.Thread(
            target=self._run, name="winrt-asyncio", daemon=True
        )
        self._thread.start()
        self._ready.wait(timeout=2.0)

    def _run(self) -> None:
        com = False
        if hasattr(ct, "windll"):
            com = ct.windll.ole32.CoInitializeEx(None, 0) in (0, 1)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._ready.set()
        try:
            loop.run_forever()
        finally:
            try:
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()
                if pending:
                    loop.run_until_complete(
                        asyncio.gather(*pending, return_exceptions=True)
                    )
            finally:
                loop.close()
                if com and hasattr(ct, "windll"):
                    ct.windll.ole32.CoUninitialize()

    def submit(self, coro: Coroutine[Any, Any, T]) -> Future[T]:
        if self._loop is None or self._loop.is_closed():
            raise RuntimeError("WinRT loop is not running")
        return asyncio.run_coroutine_threadsafe(coro, self._loop)

    def close(self) -> None:
        if self._loop is not None and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=1.5)


class WinRtMediaSession:
    """Reads and controls Windows GlobalSystemMediaTransportControls sessions."""

    def __init__(self) -> None:
        self.selected = ""
        self.last_active = ""
        self.art_key: tuple[str, ...] | None = None
        self.art = b""

    async def execute(
        self, command: str = "read", arg: float = 0.0
    ) -> MediaSnapshot:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager,
        )
        from winrt.windows.storage.streams import DataReader

        manager = await Manager.request_async()
        sessions = list(manager.get_sessions())
        ids = [s.source_app_user_model_id for s in sessions]
        current = manager.get_current_session()
        active = current.source_app_user_model_id if current else ""
        if active != self.last_active or self.selected not in ids:
            self.selected = active
        self.last_active = active

        if not ids:
            self.art_key = None
            return MediaSnapshot()

        idx = ids.index(self.selected) if self.selected in ids else 0
        if command == "cycle":
            idx = (idx + int(arg)) % len(ids)
        session = sessions[idx]
        self.selected = ids[idx]

        if command in ("next", "previous", "toggle", "pause", "play"):
            method = {
                "pause": "try_pause_async",
                "play": "try_play_async",
                "next": "try_skip_next_async",
                "previous": "try_skip_previous_async",
                "toggle": "try_toggle_play_pause_async",
            }[command]
            if not await getattr(session, method)():
                raise RuntimeError("Control unavailable")
        elif command == "seek":
            if not await session.try_change_playback_position_async(
                int(arg * 10_000_000)
            ):
                raise RuntimeError("Seeking unavailable")

        props = await session.try_get_media_properties_async()
        if props is None:
            return MediaSnapshot()

        info = session.get_playback_info()
        playing = info.playback_status == 4
        video = False
        try:
            from winrt.windows.media import MediaPlaybackType

            video = info.playback_type == MediaPlaybackType.VIDEO or props.playback_type == MediaPlaybackType.VIDEO
        except (ImportError, AttributeError, OSError, ValueError):
            # A host can omit the optional playback-type metadata.
            pass
        rate = float(info.playback_rate if info.playback_rate is not None else 1.0)
        timeline = session.get_timeline_properties()
        pos = timeline.position.total_seconds()
        end = timeline.end_time.total_seconds()
        if playing and end > 0:
            elapsed = max(
                0.0, (datetime.now(UTC) - timeline.last_updated_time).total_seconds()
            )
            pos = min(end, pos + rate * elapsed)

        key = (self.selected, props.title, props.artist, props.album_title)
        if key != self.art_key:
            self.art = b""
            try:
                if props.thumbnail:
                    stream = await props.thumbnail.open_read_async()
                    with DataReader(stream) as reader:
                        size = await reader.load_async(min(stream.size, 4_000_000))
                        buf = bytearray(size)
                        reader.read_bytes(buf)
                        self.art = bytes(buf)
            except (OSError, RuntimeError, ValueError):
                # A disappearing thumbnail must not discard playback controls.
                self.art = b""
            self.art_key = key

        return MediaSnapshot(
            title=props.title,
            artist=props.artist,
            playing=playing,
            rate=rate,
            source=self.selected,
            length=end,
            position=pos,
            at=time.monotonic(),
            art=self.art,
            video=video,
        )
