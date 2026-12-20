"""Synchronized lyrics via the documented LRCLIB v1 track-signature API."""

from __future__ import annotations

import html
import json
import math
import random
import re
import threading
import time
import unicodedata
from collections import OrderedDict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .. import __version__

SOURCES = ("LRCLIB",)
Lines = list[tuple[float, str]]

_SIGNATURE_URL = "https://lrclib.net/api/get"
_PROJECT_URL = "https://github.com/KODALIROSHAN2006/Dynamic-Island-for-windows"
_READ_LIMIT = 512 * 1024
_REQUEST_INTERVAL = 0.25
_OUTAGE_PAUSE = 30.0
_API_LOCK = threading.Lock()
_next_request_at = 0.0
_pause_until = 0.0

_OFFSET = re.compile(r"\[offset:\s*([+-]?\d{1,9})\s*\]", re.I)
_CLOCK = re.compile(r"\[(\d{1,5}):([0-5]?\d)(?:\.(\d{1,6}))?\]")


def parse_lrc(raw: str) -> Lines:
    """Read line-level LRC timestamps, allowing repeats and signed millisecond offsets."""
    header = _OFFSET.search(raw)
    offset_ms = int(header[1]) if header else 0
    timed_lines: Lines = []
    for row in raw.removeprefix("\ufeff").splitlines():
        start = 0
        timestamps = []
        while match := _CLOCK.match(row, start):
            start = match.end()
            minutes, seconds, fraction = match.groups()
            milliseconds = int((fraction or "").ljust(3, "0")[:3])
            timestamps.append((int(minutes) * 60 + int(seconds)) * 1000 + milliseconds)
        text = html.unescape(row[start:].strip())
        for milliseconds in timestamps:
            timed_lines.append(((milliseconds - offset_ms) / 1000, text))
    timed_lines.sort(key=lambda event: event[0])
    return timed_lines


def _retry_seconds(value: str | None) -> float:
    if value is not None:
        try:
            seconds = float(value)
        except ValueError:
            try:
                date = parsedate_to_datetime(value)
                if date.tzinfo is None:
                    date = date.replace(tzinfo=timezone.utc)
                seconds = (date - datetime.now(timezone.utc)).total_seconds()
            except (ValueError, TypeError, OverflowError):
                return _OUTAGE_PAUSE
        if math.isfinite(seconds):
            return max(1.0, seconds)
    return _OUTAGE_PAUSE


def _fetch_signature(query: dict[str, str]) -> object:
    """Use sequential calls and an API-wide cooldown; never automatically retry."""
    global _next_request_at, _pause_until

    request = Request(
        f"{_SIGNATURE_URL}?{urlencode(query)}",
        headers={
            "Accept": "application/json",
            "User-Agent": f"DynamicIslandPython v{__version__} ({_PROJECT_URL})",
        },
    )
    with _API_LOCK:
        now = time.monotonic()
        if now < _pause_until:
            return None
        if now < _next_request_at:
            time.sleep(_next_request_at - now)
        try:
            with urlopen(request, timeout=3.0) as response:
                if response.headers.get_content_type() != "application/json":
                    return None
                data = response.read(_READ_LIMIT + 1)
                if len(data) > _READ_LIMIT:
                    return None
                return json.loads(data)
        except HTTPError as error:
            try:
                if error.code in (429, 503):
                    delay = _retry_seconds(error.headers.get("Retry-After"))
                    _pause_until = time.monotonic() + delay * (1 + random.uniform(0, 0.2))
            finally:
                error.close()
        except (OSError, ValueError):
            return None
        finally:
            _next_request_at = time.monotonic() + _REQUEST_INTERVAL
    return None


def _label(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _duration(seconds: float) -> str:
    return f"{seconds:.2f}" if 1 <= seconds <= 3600 else ""


def lookup_provider(provider: str, title: str, artist: str, seconds: float) -> Lines:
    if provider != "LRCLIB" or not title.strip() or not artist.strip():
        return []
    query = {"track_name": title.strip(), "artist_name": artist.strip()}
    duration = _duration(seconds)
    if duration:
        query["duration"] = duration

    record = _fetch_signature(query)
    if not isinstance(record, dict) or record.get("instrumental") is True:
        return []
    if _label(record.get("trackName")) != _label(title) or _label(
        record.get("artistName")
    ) != _label(artist):
        return []
    if duration:
        measured = record.get("duration")
        if (
            isinstance(measured, bool)
            or not isinstance(measured, (int, float))
            or not math.isfinite(measured)
            or abs(measured - float(duration)) > 2
        ):
            return []
    lyrics = record.get("syncedLyrics")
    parsed = parse_lrc(lyrics) if isinstance(lyrics, str) else []
    return parsed if any(line for _, line in parsed) else []


class LyricsCatalog:
    """Bounded in-memory cache. Call search from the media job's worker."""

    def __init__(
        self,
        max_entries: int = 64,
        hit_ttl: float = 1800.0,
        miss_ttl: float = 30.0,
    ) -> None:
        self._entries: OrderedDict[
            tuple[str, str, str], tuple[float, tuple[tuple[float, str], ...]]
        ] = OrderedDict()
        self._cache_lock = threading.Lock()
        self._closed = False
        self._max_entries = max(0, max_entries)
        self._hit_ttl = hit_ttl
        self._miss_ttl = miss_ttl

    def search(
        self,
        title: str,
        artist: str,
        length: float,
        sources: tuple[str, ...] | None = None,
    ) -> Lines:
        if sources is not None and "LRCLIB" not in sources:
            return []
        key = (_label(title), _label(artist), _duration(length))
        with self._cache_lock:
            if self._closed:
                return []
            entry = self._entries.get(key)
            if entry and entry[0] > time.monotonic():
                self._entries.move_to_end(key)
                return list(entry[1])

        found = lookup_provider("LRCLIB", title, artist, length)
        ttl = self._hit_ttl if found else self._miss_ttl
        with self._cache_lock:
            if self._closed:
                return []
            self._entries[key] = (time.monotonic() + ttl, tuple(found))
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
        return found

    def close(self) -> None:
        with self._cache_lock:
            self._closed = True
            self._entries.clear()
