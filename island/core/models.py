"""Immutable data models, atomic persistence, and resilient configuration loading."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

OPENROUTER_AUTO_MODEL = "openrouter/free"


def valid_relay_url(candidate: str) -> bool:
    try:
        parsed = urlsplit(candidate)
        if (parsed.port == 0 or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment or "\\" in candidate or any(c.isspace() for c in candidate)):
            return False
        return bool(parsed.hostname) and (
            parsed.scheme == "https" or
            (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1"))
        )
    except ValueError:
        return False


def is_openrouter_free_model(model: str) -> bool:
    return bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}/[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}:free", model))


DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"
SUPPORTED_GEMINI_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-2.5-flash",
)

ALL_LYRIC_SOURCES: tuple[str, ...] = ("LRCLIB",)


@dataclass(frozen=True)
class Place:
    name: str
    region: str
    latitude: float
    longitude: float
    id: int = 0

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Place | None:
        try:
            name = raw["name"]
            region = raw["region"]
            lat = raw["latitude"]
            lon = raw["longitude"]
            ident = raw.get("id", 0)
            if (
                not isinstance(name, str)
                or not isinstance(region, str)
                or not isinstance(lat, (int, float))
                or isinstance(lat, bool)
                or not isinstance(lon, (int, float))
                or isinstance(lon, bool)
                or not -90 <= lat <= 90
                or not -180 <= lon <= 180
                or not name.strip()
                or not isinstance(ident, int)
                or isinstance(ident, bool)
            ):
                return None
            return cls(
                name=name,
                region=region,
                latitude=float(lat),
                longitude=float(lon),
                id=ident,
            )
        except (KeyError, TypeError, ValueError):
            return None


@dataclass(frozen=True)
class Policy:
    weather: bool = True
    network: bool = True
    app_volume: bool = True
    lyrics: bool = True
    effects: bool = True
    fullscreen: bool = False
    pointer_effects: bool = False


FIXED = Policy()


def atomic_write(path: Path, data: bytes) -> None:
    """Write bytes durably via temporary file, fsync, and atomic os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp")
    with tmp.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


@dataclass
class Settings:
    scale: int = 100
    gap: int = 8
    bars: str = "Bars"
    seek: str = "Lyrics"
    seek_hover: str = "Magnifier"
    transition: str = "Wave"
    background: str = "Nebula Haze"
    dnd: bool = False
    place: Place | None = None
    # Extended features (Display, Modes, Theme, Appearance, Lyrics, Activities, OBS)
    mode: str = "Normal"  # "Normal" | "Game" | "Economy"
    theme_mode: str = "Auto"  # "Auto" | "Light" | "Dark"
    monitor: str = ""  # "" (Primary) | "active" | display ID
    fullscreen_hide: bool = True
    rim: bool = True
    accent: str = "Album Art"
    lyrics_enabled: bool = True
    lyric_sources: tuple[str, ...] = ALL_LYRIC_SOURCES
    activities_enabled: bool = False
    app_volume: bool = True
    weather_enabled: bool = True
    # Gemini AI + Google Search grounding & productivity preferences
    gemini_model: str = DEFAULT_GEMINI_MODEL
    ai_web_search: bool = False
    ai_backend_url: str = ""
    openrouter_model: str = OPENROUTER_AUTO_MODEL
    clipboard_consent: bool = True
    pomodoro_focus_min: int = 25
    pomodoro_short_min: int = 5
    pomodoro_long_min: int = 15

    @classmethod
    def load(cls, path: Path) -> Settings:
        """Load settings while isolating field-level corruption instead of resetting all preferences."""
        cfg = cls()
        try:
            raw = json.loads(path.read_bytes())
        except (OSError, ValueError):
            return cfg
        if not isinstance(raw, dict):
            return cfg

        if isinstance(raw.get("scale"), int) and not isinstance(raw["scale"], bool):
            cfg.scale = raw["scale"]
        if isinstance(raw.get("gap"), int) and not isinstance(raw["gap"], bool):
            cfg.gap = raw["gap"]
        for pkey, lo, hi in (
            ("pomodoro_focus_min", 1, 90),
            ("pomodoro_short_min", 1, 45),
            ("pomodoro_long_min", 1, 60),
        ):
            pval = raw.get(pkey)
            if isinstance(pval, int) and not isinstance(pval, bool):
                setattr(cfg, pkey, max(lo, min(hi, pval)))

        for key in (
            "bars",
            "seek",
            "seek_hover",
            "transition",
            "background",
            "accent",
        ):
            val = raw.get(key)
            if isinstance(val, str) and val:
                if key == "background":
                    if val in ("Stars", "Matrix + Stars"):
                        val = "Falling Stars"
                    if val not in ("Nebula Haze", "Falling Stars", "Rising Embers"):
                        continue
                setattr(cfg, key, val)
        if isinstance(raw.get("monitor"), str):
            cfg.monitor = raw["monitor"]
        raw_gemini_model = raw.get("gemini_model")
        if isinstance(raw_gemini_model, str) and raw_gemini_model.strip() in SUPPORTED_GEMINI_MODELS:
            cfg.gemini_model = raw_gemini_model.strip()
        raw_router_model = raw.get("openrouter_model")
        if isinstance(raw_router_model, str) and is_openrouter_free_model(raw_router_model):
            cfg.openrouter_model = raw_router_model
        raw_backend_url = raw.get("ai_backend_url")
        if isinstance(raw_backend_url, str):
            trimmed_url = raw_backend_url.strip().rstrip("/")
            if (trimmed_url == "openrouter:" or trimmed_url.startswith("ollama:")
                    or valid_relay_url(trimmed_url)):
                cfg.ai_backend_url = trimmed_url
        if raw.get("theme_mode") in ("Auto", "Light", "Dark"):
            cfg.theme_mode = raw["theme_mode"]

        for bkey in (
            "dnd",
            "fullscreen_hide",
            "rim",
            "lyrics_enabled",
            "activities_enabled",
            "app_volume",
            "weather_enabled",
            "ai_web_search",
            "clipboard_consent",
        ):
            if isinstance(raw.get(bkey), bool):
                setattr(cfg, bkey, raw[bkey])

        if isinstance(raw.get("lyric_sources"), list):
            # Keep existing LRCLIB consent; do not silently enable a new service.
            cfg.lyric_sources = tuple(
                src for src in ALL_LYRIC_SOURCES if src in raw["lyric_sources"]
            )

        if isinstance(raw.get("place"), dict):
            cfg.place = Place.from_dict(raw["place"])

        cfg.scale = max(85, min(130, cfg.scale))
        cfg.gap = max(0, min(24, cfg.gap))
        return cfg

    def save(self, path: Path) -> None:
        payload = dict(asdict(self), version=4)
        payload["lyric_sources"] = list(self.lyric_sources)
        atomic_write(path, json.dumps(payload, ensure_ascii=False).encode("utf-8"))


@dataclass(frozen=True)
class AudioState:
    device: str = ""
    level: int = 0
    mute: bool = False
    player: bool = False
    form_factor: int | None = None
    endpoint_id: str = ""


@dataclass(frozen=True)
class DisplayInfo:
    id: str
    label: str
    x: int
    y: int
    width: int
    height: int
    primary: bool = False


@dataclass(frozen=True)
class LiveTask:
    name: str
    subtitle: str
    value: str
    percent: int | None = None
    is_download: bool = False
    waiting: bool = False


@dataclass(frozen=True)
class ObsState:
    link: str = "Closed"  # "Closed" | "Connecting" | "Ready" | "Disabled" | "Refused"
    recording: bool = False
    paused: bool = False
    busy: bool = False
    scene: str = ""
    elapsed: float = 0.0
    byte_count: int = 0


@dataclass(frozen=True)
class SystemStats:
    cpu_percent: float = 0.0
    ram_percent: float = 0.0
    ram_used_gb: float = 0.0
    ram_total_gb: float = 0.0
    cpu_cores: int = 0
    history_cpu: tuple[float, ...] = ()
    history_ram: tuple[float, ...] = ()


HeadsetState = tuple[str, int | None]


@dataclass(frozen=True)
class SystemStatus:
    network: tuple[str, str] = ("", "")
    vpn: tuple[str, ...] = ()
    charge: tuple[bool, int] | None = None
    microphone: bool = False
    camera: bool = False


@dataclass(frozen=True)
class MediaSnapshot:
    title: str = ""
    artist: str = ""
    playing: bool = False
    rate: float = 1.0
    source: str = ""
    length: float = 0.0
    position: float = 0.0
    at: float = 0.0
    art: bytes = b""
    video: bool = False

    @property
    def active(self) -> bool:
        return bool(self.title)

    @property
    def track_key(self) -> str:
        return str((self.source, self.artist, self.title)) if self.title else ""


@dataclass(frozen=True)
class ToastNotice:
    kind: str
    title: str
    detail: str
    start: float
    until: float
    device_icon: str = ""


@dataclass(frozen=True)
class ShelfItem:
    uid: str
    name: str
    digest: str
    text: str = ""
    created: float = 0.0
    pixels: str = ""
    image: bool = False


@dataclass(frozen=True)
class AppSnapshot:
    media: MediaSnapshot = field(default_factory=MediaSnapshot)
    lines: tuple[tuple[float, str], ...] = ()
    bands: tuple[float, ...] = (0.0, 0.0, 0.0, 0.0, 0.0)
    system: SystemStatus = field(default_factory=SystemStatus)
    output: AudioState = field(default_factory=AudioState)
    player_audio: AudioState = field(default_factory=AudioState)
    activities: tuple[LiveTask, ...] = ()
    obs: ObsState = field(default_factory=ObsState)
    system_stats: SystemStats = field(default_factory=SystemStats)
    brightness: int | None = None
    headset: HeadsetState | None = None
    paused_source: str = ""
    notice: ToastNotice | None = None
    forecast: dict[str, Any] = field(default_factory=dict)
    city_results: tuple[Place, ...] = ()
    update_info: dict[str, Any] = field(default_factory=dict)
    update_progress: int = -1
    restarting: bool = False
