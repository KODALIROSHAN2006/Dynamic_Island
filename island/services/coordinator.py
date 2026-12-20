"""Central service coordinator orchestrating Windows adapters, caches, and GUI-safe callbacks."""

from __future__ import annotations

import ctypes as ct
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from queue import SimpleQueue
from typing import Any

from ..adapters import win_audio, win_media, win_system, win_window
from ..core.clock import PlaybackClock
from ..core.earbud_notice import bluetooth_device_icon
from ..core.models import (
    AudioState,
    HeadsetState,
    MediaSnapshot,
    Place,
    Settings,
    SystemStats,
    SystemStatus,
    ToastNotice,
)
from ..core.notifications import (
    BluetoothTracker,
    SystemAlertTracker,
    create_toast,
)
from ..core.strings import LABELS as S
from . import lyrics, resources_monitor, updater, weather


def _init_com_thread() -> None:
    if hasattr(ct, "windll"):
        ct.windll.ole32.CoInitializeEx(None, 0)


class IslandCoordinator:
    """Thread-safe service coordinator delivering results onto the GUI thread."""

    def __init__(self, cfg: Settings, live: bool) -> None:
        self.cfg = cfg
        self.live = live

        self.io_pool = ThreadPoolExecutor(max_workers=6)
        self.audio_pool = ThreadPoolExecutor(
            max_workers=1, initializer=_init_com_thread
        )
        self.wmi_pool = ThreadPoolExecutor(
            max_workers=1, initializer=_init_com_thread
        )
        self.winrt_worker = win_media.WinRtAsyncWorker() if live else None

        self.pending: set[str] = set()
        self.next_due: dict[str, float] = {}
        self.gui_queue: SimpleQueue[Callable[[], None]] = SimpleQueue()

        self.catalog = lyrics.LyricsCatalog()
        self.session = win_media.WinRtMediaSession()
        self.brightness_ctl = win_system.BrightnessController()

        self.media = MediaSnapshot()
        self.track = ""
        self.clock = PlaybackClock()
        self.paused_at = 0.0
        self.lines: lyrics.Lines = []

        self.system = SystemStatus()
        self.alerts = SystemAlertTracker()
        self.bt = BluetoothTracker()
        self.audio_endpoint_epoch = 0
        self.headset_endpoint_epoch = -1

        self.output = AudioState()
        self.player_audio = AudioState()
        self.light: int | None = None
        self.notice: ToastNotice | None = None
        self.last_track_toast = 0.0

        self.forecast: dict[str, Any] = {}
        self.city_revision = 0
        self.searching_city = False
        self.results: list[Place] = []

        self.update: dict[str, Any] = {}
        self.progress = -1
        self.restarting = False

        self.resource_monitor = resources_monitor.ResourceMonitor()
        self.resources_visible = False
        self.system_stats = SystemStats()
        self._bands_lock = threading.Lock()
        self._bands: list[float] = [0.0] * 5
        self.stop_event = threading.Event()
        self.fft_thread: threading.Thread | None = None
        self.fft_retry_at = 0.0

        self.audio_serial = 0
        self.bright_serial = 0
        self.seek_serial = 0
        self.last_light_req = 0.0
        self.light_request: int | None = None
        self.bt_lyric_delay = 0.15
        self.dirty = True

    @property
    def bands(self) -> list[float]:
        with self._bands_lock:
            return list(self._bands)

    @bands.setter
    def bands(self, values: list[float]) -> None:
        with self._bands_lock:
            self._bands = list(values)
        self.dirty = True

    @property
    def headset(self) -> HeadsetState | None:
        return self.bt.headset

    @headset.setter
    def headset(self, value: HeadsetState | None) -> None:
        self.bt.headset = value
        self.headset_endpoint_epoch = self.audio_endpoint_epoch if value is not None else -1
        self.dirty = True

    @property
    def display_headset(self) -> HeadsetState | None:
        """Do not show an old device's battery under a newly selected audio output."""
        if self.headset_endpoint_epoch != self.audio_endpoint_epoch:
            return None
        return self.bt.headset

    @property
    def paused_source(self) -> str:
        return self.bt.paused_source

    @paused_source.setter
    def paused_source(self, value: str) -> None:
        self.bt.paused_source = value
        self.dirty = True

    def toast(
        self, kind: str, title: str, detail: str = "", stay: float = 3.0, *, device_icon: str = ""
    ) -> None:
        if self.cfg.mode == "Game" and kind != "Finished":
            return
        now = time.monotonic()
        updated = create_toast(
            kind=kind,
            title=title,
            detail=detail,
            now=now,
            stay=stay,
            dnd=self.cfg.dnd,
            active_notice=self.notice,
        )
        if updated is not self.notice:
            self.notice = replace(updated, device_icon=device_icon) if updated and device_icon else updated
            self.dirty = True

    def submit_job(
        self,
        key: str,
        work: Callable[[], Any],
        done: Callable[[Any], None],
        pool: ThreadPoolExecutor | None = None,
        fail: Callable[[], None] | None = None,
    ) -> None:
        if key and key in self.pending:
            return
        if key:
            self.pending.add(key)

        def execute() -> None:
            callback: Callable[[], None] | None
            try:
                result = work()
            except Exception:
                callback = fail
            else:
                callback = lambda: done(result)  # noqa: E731

            def deliver() -> None:
                self.pending.discard(key)
                if callback is not None:
                    callback()
                self.dirty = True

            self.gui_queue.put(deliver)

        (pool or self.io_pool).submit(execute)

    def _submit_winrt(
        self,
        key: str,
        coro_factory: Callable[[], Any],
        done: Callable[[Any], None],
        fail: Callable[[], None] | None = None,
    ) -> None:
        if self.winrt_worker is None:
            return
        if key and key in self.pending:
            return
        if key:
            self.pending.add(key)
        try:
            future = self.winrt_worker.submit(coro_factory())
        except Exception:
            self.pending.discard(key)
            if fail is not None:
                fail()
            return

        def on_complete(fut: Any) -> None:
            callback: Callable[[], None] | None
            try:
                result = fut.result()
            except Exception:
                callback = fail
            else:
                callback = lambda: done(result)  # noqa: E731

            def deliver() -> None:
                self.pending.discard(key)
                if callback is not None:
                    callback()
                self.dirty = True

            self.gui_queue.put(deliver)

        future.add_done_callback(on_complete)

    def due(self, key: str, interval: float) -> bool:
        now = time.monotonic()
        if key in self.pending or now < self.next_due.get(key, 0.0):
            return False
        self.next_due[key] = now + interval
        return True

    def tick(self) -> None:
        while not self.gui_queue.empty():
            self.gui_queue.get()()

        if self.notice is not None and self.notice.until <= time.monotonic():
            self.notice = None
            self.dirty = True

        if not self.live:
            return

        if self.due("system", 3.0):
            self.submit_job("system", win_system.read_system_status, self.apply_status)

        if self.due("media", 0.35 if self.media.playing else 1.0):
            self.control("read")

        if self.due("audio", 0.25):
            self.volume()

        if self.due("light", 3.0) and self.light_request is None:
            self.brightness()

        if (
            self.light_request is not None
            and time.monotonic() - self.last_light_req >= 0.05
        ):
            target = self.light_request
            self.light_request = None
            self.brightness(target)

        if (self.output.device or self.headset) and self.due("bt", 1.5):
            device = self.output.device
            endpoint_id = self.output.endpoint_id
            endpoint_epoch = self.audio_endpoint_epoch
            if device:
                self._submit_winrt(
                    "bt",
                    lambda: win_system.query_headset_async(device, endpoint_id),
                    lambda h: self.apply_headset(device, h, endpoint_epoch),
                )
            else:
                self.apply_headset(device, None, endpoint_epoch)

        if self.cfg.weather_enabled and self.due("weather", 900.0):
            self.refresh_forecast()

        if (
            self.cfg.mode != "Game"
            and self.due("resources", 1.0 if self.resources_visible and self.cfg.mode != "Economy" else 5.0)
        ):
            self.submit_job("resources", self.resource_monitor.read, self.apply_resources)

    def apply_resources(self, stats: SystemStats) -> None:
        self.system_stats = stats
        self.dirty = True

    def apply_status(self, current: SystemStatus) -> None:
        self.system = current
        for kind, title, detail in self.alerts.update(current, True):
            self.toast(kind, title, detail)
        self.dirty = True

    def apply_headset(
        self, device: str, new: HeadsetState | None, endpoint_epoch: int | None = None
    ) -> None:
        if self.output.device != device or (
            endpoint_epoch is not None and endpoint_epoch != self.audio_endpoint_epoch
        ):
            return
        if new is not None:
            self.headset_endpoint_epoch = self.audio_endpoint_epoch
            self.bt.device_icon = bluetooth_device_icon(new[0], self.output.form_factor)
        should_pause, alert = self.bt.process(
            new=new,
            is_playing=self.media.playing,
            track_key=self.track,
        )
        if should_pause:
            self.control("pause")
        if alert is not None:
            kind, title, detail, stay = alert
            self.toast(kind, title, detail, stay=stay, device_icon=self.bt.device_icon)
        self.dirty = True

    def volume(
        self, action: str = "", value: int = 0, player: bool = False
    ) -> None:
        source = self.media.source if player else ""
        if player and not source:
            return
        key = "player" if player else "audio"
        if action:
            self.audio_serial += 1
            current = self.player_audio if player else self.output
            level = max(
                0, min(100, (current.level if action == "step" else 0) + value)
            )
            preview = AudioState(
                device=current.device,
                level=current.level if action == "mute" else level,
                mute=(not current.mute)
                if action == "mute"
                else (current.mute and not level),
                player=player,
                form_factor=current.form_factor,
                endpoint_id=current.endpoint_id,
            )
            if player:
                self.player_audio = preview
            else:
                self.output = preview
            self.dirty = True

        serial = self.audio_serial

        def accept(state: AudioState) -> None:
            if serial != self.audio_serial:
                return
            if player:
                if source == self.media.source:
                    self.player_audio = state
                return
            old = self.output
            self.output = state
            if (old.device, old.endpoint_id) != (state.device, state.endpoint_id):
                self.audio_endpoint_epoch += 1
                self.stop_event.set()  # Reopen WASAPI on the new endpoint.
                self.fft_retry_at = 0.0
                self.dirty = True
                self.next_due["bt"] = 0.0
            elif old.device and old != state and not action:
                self.toast("Volume", S["Volume"], stay=1.5)

        def fail() -> None:
            if player:
                self.player_audio = AudioState()
            if not action:
                self.next_due[key] = time.monotonic() + 1.0
            if action:
                self.toast("Notice", S["Audio"])

        self.submit_job(
            "" if action else key,
            lambda: win_audio.adjust_volume(action, value, source),
            accept,
            self.audio_pool,
            fail,
        )

    def brightness(self, value: int | None = None) -> None:
        self.last_light_req = time.monotonic()
        serial = self.bright_serial

        def accept(result: int | None) -> None:
            if serial == self.bright_serial:
                self.light = result

        self.submit_job(
            "light" if value is None else "",
            lambda: self.brightness_ctl.query_or_set(value),
            accept,
            self.wmi_pool,
        )

    def set_light(self, level: int) -> None:
        if self.light is not None:
            self.bright_serial += 1
            self.light_request = self.light = max(0, min(100, level))
            self.dirty = True

    def control(self, command: str, arg: float = 0.0) -> None:
        if command != "read":
            self.seek_serial += 1
        serial = self.seek_serial
        fail = None if command == "read" else lambda: self.toast("Notice", S["Media"])

        def accept(report: MediaSnapshot) -> None:
            if serial == self.seek_serial:
                self.apply_media(report, force=(command != "read"))

        self._submit_winrt(
            "media" if command == "read" else "",
            lambda: self.session.execute(command, arg),
            accept,
            fail,
        )

    def open_media_source(self) -> None:
        source = self.media.source
        title = self.media.title
        if source:
            self.submit_job(
                "open_source",
                lambda: win_window.open_source_app(source, title),
                lambda _: None,
            )

    def apply_media(self, snapshot: MediaSnapshot, force: bool = False) -> None:
        if not snapshot.active:
            self.stop_event.set()
            if self.media.active:
                self.dirty = True
            self.media = MediaSnapshot()
            return
        if snapshot.at < self.clock.stamp:
            return
        key = snapshot.track_key
        self.clock.report(
            key=key,
            stamp=snapshot.at,
            value=snapshot.position,
            rate=snapshot.rate if snapshot.playing else 0.0,
            force=force,
        )
        if snapshot.playing or self.track != key or self.media.playing:
            self.paused_at = time.monotonic()
        self.media = snapshot
        if self.track != key:
            now = time.monotonic()
            if self.track and now - self.last_track_toast >= 1.0:
                self.toast("Toast", snapshot.title, snapshot.artist, 2.0)
            self.last_track_toast = now
            self.track = key
            self.lines = []
            self.player_audio = AudioState()

            def accept_lyrics(found: lyrics.Lines) -> None:
                if self.track == key:
                    self.lines = found

            if (
                self.live
                and self.cfg.lyrics_enabled
                and self.cfg.lyric_sources
                and snapshot.artist
                and snapshot.title
            ):
                self.submit_job(
                    "",
                    lambda: self.catalog.search(
                        snapshot.title,
                        snapshot.artist,
                        snapshot.length,
                        sources=self.cfg.lyric_sources,
                    ),
                    accept_lyrics,
                )

        if not self.live or not snapshot.playing or self.cfg.mode in ("Game", "Economy"):
            self.stop_event.set()
        elif (self.fft_thread is None or not self.fft_thread.is_alive()) and time.monotonic() >= self.fft_retry_at:
            self.stop_event = threading.Event()
            self.fft_thread = threading.Thread(
                target=self._run_spectrum, name="wasapi-fft", daemon=True
            )
            self.fft_thread.start()
        self.dirty = True

    def _run_spectrum(self) -> None:
        try:
            win_audio.capture_loopback_spectrum(
                self.stop_event,
                lambda levels: setattr(self, "bands", levels),
            )
        except (OSError, RuntimeError, LookupError, ImportError, ValueError):
            self.fft_retry_at = time.monotonic() + 10
        finally:
            self.bands = [0.0] * 5

    def refresh_forecast(self) -> None:
        place = self.cfg.place

        def accept(report: dict[str, Any]) -> None:
            if self.cfg.place == place:
                self.forecast = report
            else:
                self.next_due["weather"] = 0.0

        def fail() -> None:
            if self.cfg.place != place:
                self.next_due["weather"] = 0.0
                return
            self.next_due["weather"] = time.monotonic() + 60.0
            self.forecast = {"error": True}

        self.submit_job(
            "weather",
            lambda: weather.fetch_forecast(place),
            accept,
            fail=fail,
        )

    def search_city(self, text: str) -> None:
        self.city_revision += 1
        version = self.city_revision
        self.results = []
        self.dirty = True
        query = text.strip()
        self.searching_city = bool(query)
        if not query:
            return

        def failed() -> None:
            if version == self.city_revision:
                self.searching_city = False

        def accept_local(local: list[Place]) -> None:
            if version != self.city_revision:
                return
            self.results = local
            self.searching_city = len(query) >= 3
            if self.searching_city:
                self.submit_job(
                    "",
                    lambda: weather.live_places(query),
                    lambda remote: self._merge_cities(version, local, remote),
                    fail=failed,
                )

        self.submit_job("", lambda: weather.local_places(query), accept_local, fail=lambda: accept_local([]))

    def _merge_cities(
        self, version: int, local: list[Place], remote: list[Place]
    ) -> None:
        if version == self.city_revision:
            self.searching_city = False
            self.results = weather.merge_places(local, remote)

    def check_updates(self) -> None:
        self.update = {}
        self.submit_job(
            "release",
            updater.check_latest,
            lambda r: setattr(self, "update", r or {"error": True}),
            fail=self._update_error,
        )

    def _update_error(self) -> None:
        self.progress = -1
        self.update = {"error": True}
        self.dirty = True

    def install_update(self) -> None:
        self.progress = 0
        self.submit_job(
            "install",
            lambda: updater.install_update(
                self.update,
                lambda pct: self.gui_queue.put(
                    lambda: setattr(self, "progress", pct)
                ),
            ),
            lambda _: setattr(self, "restarting", True),
            fail=self._update_error,
        )

    def close(self) -> None:
        self.stop_event.set()
        self.catalog.close()
        if self.winrt_worker is not None:
            self.winrt_worker.close()
        for pool in (self.io_pool, self.audio_pool, self.wmi_pool):
            pool.shutdown(wait=False, cancel_futures=True)
        if self.fft_thread is not None:
            self.fft_thread.join(timeout=2.0)
