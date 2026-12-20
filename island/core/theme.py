"""Centralized Apple iOS-inspired design system: Light & Dark semantic palettes, radii, badges, and typography."""

from __future__ import annotations

from dataclasses import dataclass

# Shared high-contrast core accents (preserved at module level for core tests and helpers)
BLUE = "#0A84FF"
LIGHT_BLUE = "#007AFF"
EARBUD_CHARGE = "#30D158"
ON = "#30D158"
LIGHT_ON = "#34C759"
DANGER = "#FF453A"
LIGHT_DANGER = "#FF3B30"
AMBER = "#FBBF24"
HOT = "#FF5A32"
BLACK = "#000000"
WHITE = "#FFFFFF"
SECOND = "#B6B6BE"
TERTIARY = "#95959F"
FILL = "#14FFFFFF"
PRESS = "#24FFFFFF"
SHADE = "#73000000"
CARD = "#1C1C1E"
ICE = "#85D9FF"
SKY = "#519DFA"
MIST = "#DAEAFD"
DEEP = "#0A263C"
GOLD = "#FFE077"
BAND = "#C9CDD3"
PAD = "#969DA8"
SHELL = "#A4ABB3"
DRIVER = "#30353C"
STEM = "#C4C6CB"
VENT = "#414146"
TRACK = "#424249"
PINK = "#FF375F"
PURPLE = "#BF5AF2"
INDIGO = "#5E5CE6"
TEAL = "#32ADE6"
ORANGE = "#FF9F0A"
LIGHT_ORANGE = "#FF9500"
YELLOW = "#FFD60A"
CYAN = "#64D2FF"
SLATE_BADGE = "#636366"

ACCENTS: tuple[tuple[str, str], ...] = (
    ("Album Art", ""),
    ("White", WHITE),
    ("Red", DANGER),
    ("Orange", ORANGE),
    ("Yellow", YELLOW),
    ("Green", ON),
    ("Sky", CYAN),
    ("Blue", BLUE),
    ("Purple", PURPLE),
    ("Pink", PINK),
)

ACCENT_BY_NAME: dict[str, str] = {name: color for name, color in ACCENTS}

# Semantic iOS Settings / Menu rounded-square badge colors
BADGE_COLORS: dict[str, str] = {
    "AiSearch": INDIGO,
    "StudyHub": "#FF9500",
    "TimerSet": ORANGE,
    "Shelf": BLUE,
    "Clipboard": TEAL,
    "Weather": "#007AFF",
    "Notifications": DANGER,
    "Resources": "#5856D6",
    "AiSettings": "#5856D6",
    "Settings": SLATE_BADGE,
    "Look": PURPLE,
    "Modes": BLUE,
    "LyricsMenu": PINK,
    "Activities_row": ON,
    "ai_web_search": BLUE,
    "rim": PURPLE,
    "Transition": ORANGE,
    "Advanced": SLATE_BADGE,
    "Update": BLUE,
    "Qr": INDIGO,
    "clipboard_consent": TEAL,
    "fullscreen_hide": SLATE_BADGE,
    "autostart": INDIGO,
    "dnd": INDIGO,
    "mode_monitor": BLUE,
    "mode_auto_hide": SLATE_BADGE,
    "mode_Normal": ORANGE,
    "mode_Game": INDIGO,
    "mode_Economy": ON,
    "lyrics_enabled": PINK,
    "Screen": BLUE,
    "Region": INDIGO,
}

# Typography & spacing constitution
FONTS = ["Segoe UI Variable Display", "Segoe UI Variable", "Segoe UI", "sans-serif"]
MONO_FONTS = ["Cascadia Mono", "Consolas", "monospace"]

RADIUS = 28
CARD_RADIUS = 18
CONTROL_RADIUS = 12
ICON_CAPSULE_RADIUS = 8
INSET = 8

TIMING_MORPH_SEC = 0.19
TIMING_FADE_SEC = 0.15


@dataclass(frozen=True)
class ThemePalette:
    name: str
    is_dark: bool
    surface_pill: str
    surface_solid: str
    surface_card: str
    surface_card_solid: str
    surface_media: str
    fill: str
    press: str
    hairline: str
    specular: str
    text: str
    second: str
    tertiary: str
    accent: str
    on: str
    danger: str
    amber: str
    ice: str
    track: str
    thumb: str
    shade: str
    shadow_alpha: int
    bass_fill: str
    bass_outline: str
    drop_tint: str
    input_bg: str


DARK_PALETTE = ThemePalette(
    name="dark",
    is_dark=True,
    surface_pill="#DB121216",
    surface_solid="#000000",
    surface_card="#161619",
    surface_card_solid="#1B1B1E",
    surface_media="#E6161C28",
    fill="#3D787880",
    press="#57787880",
    hairline="#24FFFFFF",
    specular="#42FFFFFF",
    text="#FFFFFF",
    second="#BEBEC7",
    tertiary="#8C8C98",
    accent="#0A84FF",
    on="#30D158",
    danger="#FF453A",
    amber="#FF9F0A",
    ice="#64D2FF",
    track="#57787880",
    thumb="#FFFFFF",
    shade="#73000000",
    shadow_alpha=136,
    bass_fill="#121216",
    bass_outline="#64D2FF",
    drop_tint="#330A84FF",
    input_bg="#27272B",
)

LIGHT_PALETTE = ThemePalette(
    name="light",
    is_dark=False,
    surface_pill="#DEFFFFFF",
    surface_solid="#F2F2F7",
    surface_card="#E6FFFFFF",
    surface_card_solid="#FFFFFF",
    surface_media="#E6F4F7FC",
    fill="#1F787880",
    press="#30787880",
    hairline="#243C3C43",
    specular="#EBFFFFFF",
    text="#000000",
    second="#54545F",
    tertiary="#777782",
    accent="#007AFF",
    on="#34C759",
    danger="#FF3B30",
    amber="#FF9500",
    ice="#0284C7",
    track="#33787880",
    thumb="#FFFFFF",
    shade="#260F172A",
    shadow_alpha=42,
    bass_fill="#FFFFFF",
    bass_outline="#007AFF",
    drop_tint="#29007AFF",
    input_bg="#1F767680",
)


def resolve_theme_name(mode: str, os_is_dark: bool = True) -> str:
    """Resolve user preference ('Auto' | 'Light' | 'Dark') into 'light' or 'dark'."""
    if mode == "Light":
        return "light"
    if mode == "Dark":
        return "dark"
    return "dark" if os_is_dark else "light"


def get_palette(resolved_theme: str) -> ThemePalette:
    return LIGHT_PALETTE if resolved_theme == "light" else DARK_PALETTE


def badge_color(key: str, dark: bool = True) -> str | None:
    """Return semantic iOS rounded-square icon badge hex if registered for key."""
    base = BADGE_COLORS.get(key)
    if base is None:
        return None
    if not dark:
        if base == BLUE:
            return LIGHT_BLUE
        if base == ON:
            return LIGHT_ON
        if base == DANGER:
            return LIGHT_DANGER
        if base == ORANGE:
            return LIGHT_ORANGE
    return base


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    if len(value) == 8:
        value = value[2:]
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def contrast_ink(bg_hex: str) -> str:
    """Pick crisp black or white foreground ink with sufficient luminance contrast against bg_hex."""
    r, g, b = _hex_to_rgb(bg_hex)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#0B0E14" if lum > 0.62 else WHITE


_AMBER_RGB = _hex_to_rgb(AMBER)
_HOT_RGB = _hex_to_rgb(HOT)


def heat(seconds: float) -> str:
    """Linearly interpolate final-10-second countdown color between AMBER and HOT."""
    ratio = max(0.0, min(1.0, 1.0 - seconds / 10.0))
    r = round(_AMBER_RGB[0] + (_HOT_RGB[0] - _AMBER_RGB[0]) * ratio)
    g = round(_AMBER_RGB[1] + (_HOT_RGB[1] - _AMBER_RGB[1]) * ratio)
    b = round(_AMBER_RGB[2] + (_HOT_RGB[2] - _AMBER_RGB[2]) * ratio)
    return f"#{r:02x}{g:02x}{b:02x}"


def resolve_accent(
    accent_name: str, fallback: str = "", dark: bool = True
) -> str:
    """Resolve user-selected accent swatch name into an RGB hex string tailored for Light/Dark."""
    default_blue = BLUE if dark else LIGHT_BLUE
    if not fallback:
        fallback = default_blue
    if accent_name == "White":
        return WHITE if dark else "#111827"
    if accent_name == "Blue":
        return default_blue
    if accent_name == "Sky":
        return CYAN if dark else "#0284C7"
    if accent_name == "Green":
        return ON if dark else LIGHT_ON
    if accent_name == "Red":
        return DANGER if dark else LIGHT_DANGER
    color = ACCENT_BY_NAME.get(accent_name, "")
    return color or fallback
