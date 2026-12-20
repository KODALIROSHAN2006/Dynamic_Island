"""Shared viewport geometry, timing helpers, and layout constants."""

from __future__ import annotations

import math

from ...core.strings import OPTIONS, menu_entries
from ...services.ai_search import ASSISTANT_EMPTY_HEIGHT, ASSISTANT_MAX_HEIGHT

MENU_CARD_TOP = 33
MENU_CARD_MARGIN = 8
MENU_CARD_ROW_HEIGHT = 46
MENU_CARD_PADDING = 4
MENU_CARD_OVERHEAD = MENU_CARD_TOP + MENU_CARD_PADDING + MENU_CARD_MARGIN

SIZES: dict[str, tuple[int, int]] = {
    "Idle": (126, 36),
    "IdleBig": (368, 184),
    "AiSearch": (416, 348),
    "Menu": (314, MENU_CARD_OVERHEAD + MENU_CARD_ROW_HEIGHT * len(menu_entries())),
    "StudyHub": (406, 360),
    "Clipboard": (428, 412),
    "Notifications": (368, 272),
    "Settings": (362, 424),
    "AiSettings": (362, 264),
    "Look": (366, 384),
    "Resources": (366, 224),
    "Shelf": (388, 238),
    "TimerSet": (314, 192),
    "Timer": (146, 38),
    "TimerBig": (326, 92),
    "Finished": (310, 76),
    "Quick": (340, 182),
    "Weather": (352, 208),
    "Place": (354, 372),
    "Qr": (298, 146),
    "Update": (344, 206),
    "Media": (224, 38),
    "MediaBig": (398, 262),
    "Volume": (254, 38),
    "Brightness": (254, 38),
    "Headset": (352, 64),
    "Toast": (326, 76),
    "Disconnected": (324, 68),
    "Notice": (322, 76),
    "Charge": (250, 42),
    "Focus": (228, 38),
    "Loading": (200, 40),
    "Network": (304, 60),
    "Audio": (320, 66),
}


def duration(value: float, full: bool = False) -> str:
    minutes, seconds = divmod(max(0, math.ceil(value)), 60)
    if minutes >= 60:
        return f"{minutes // 60}:{minutes % 60:02}:{seconds:02}"
    return f"{minutes:02}:{seconds:02}" if full else f"{minutes}:{seconds:02}"


def shift(age: float) -> float:
    return 6.0 * math.sin(16.0 * math.pi * age) if age % 1.5 < 0.5 else 0.0


def resolve_target_size(
    view: str,
    picker: str = "",
    timer_total: float = 0.0,
    search_height: int | None = None,
) -> tuple[int, int]:
    if view == "Menu":
        return 314, MENU_CARD_OVERHEAD + MENU_CARD_ROW_HEIGHT * len(menu_entries())
    if view == "Picker":
        return 352, 54 + 46 * len(OPTIONS[picker])
    if view == "AiSearch" and search_height is not None:
        return SIZES["AiSearch"][0], max(ASSISTANT_EMPTY_HEIGHT, min(ASSISTANT_MAX_HEIGHT, round(search_height)))
    if view == "Media" and timer_total:
        return 306, 38
    return SIZES[view]
