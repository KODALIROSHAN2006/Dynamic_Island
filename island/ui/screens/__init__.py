"""Screen registry and dispatch for Dynamic Island views."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .common import SIZES, duration, resolve_target_size, shift

if TYPE_CHECKING:
    from ..primitives import Surface, Target

__all__ = [
    "SIZES",
    "duration",
    "render",
    "resolve_target_size",
    "shift",
]


def render(c: Surface, view: str) -> list[Target]:
    if view in (
        "Menu",
        "Settings",
        "AiSettings",
        "Look",
        "Picker",
        "Place",
        "Qr",
        "Update",
    ):
        from .settings import render_settings_screen

        render_settings_screen(c, view)
    elif view in ("StudyHub", "Notifications"):
        from .study import render_study_screen

        render_study_screen(c, view)
    elif view in (
        "Resources",
        "AiSearch",
    ):
        from .extras import render_extras_screen

        render_extras_screen(c, view)
    elif view in ("Idle", "IdleBig"):
        from .clock import render_clock

        render_clock(c, view == "Idle")
    elif view in ("Timer", "TimerSet", "TimerBig", "Finished"):
        from .timer import render_timer

        render_timer(c, view)
    elif view == "Quick":
        from .quick import render_controls

        render_controls(c)
    elif view == "Weather":
        from .weather import render_weather

        render_weather(c)
    elif view in ("Media", "MediaBig"):
        from .media import render_player

        render_player(c, view == "Media")
    elif view in ("Clipboard", "Shelf"):
        from .shelf import render_shelf

        render_shelf(c)
    else:
        from .notices import render_notice

        render_notice(c, view)
    return c.finish()
