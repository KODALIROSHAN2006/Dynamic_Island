"""Apple Control Center-inspired Quick Controls panel renderer."""

from __future__ import annotations

from ...core import theme as t
from ...core.strings import LABELS as S
from ..primitives import Slider, Surface


def render_controls(c: Surface) -> None:
    u = c.u
    pal = c.pal
    coord = u.coordinator
    keys = [
        "Previous",
        "Pause" if coord.media.playing else "Play",
        "Next",
        "Unmute" if coord.output.mute else "Mute",
        "dnd",
        "Menu",
    ]
    for idx, key in enumerate(keys):
        is_dnd_on = key == "dnd" and u.cfg.dnd
        is_muted = key == "Unmute"
        fill = t.INDIGO if is_dnd_on else None
        color = (
            t.WHITE
            if is_dnd_on
            else (pal.danger if is_muted else pal.text)
        )
        c.button(
            key,
            10 + 108 * (idx % 3),
            9 + 41 * (idx // 3),
            104,
            36,
            S["On" if u.cfg.dnd else "Off"] if key == "dnd" else S[key],
            color=color,
            fill_color=fill,
        )
    c.card(10, 94, c.w - 20, 36, r=13)
    for key, level, x in [
        ("Brightness", coord.light, 18),
        ("Volume", coord.output.level, 184 if coord.light is not None else 100),
    ]:
        if level is None:
            continue
        c.glyph(
            "sun"
            if key == "Brightness"
            else ("volume-x" if coord.output.mute else "volume-2"),
            x + 8,
            112,
            17,
            pal.text,
        )
        Slider(c, key, x + 31, 112, 68, level / 100.0)
        c.text(f"{level}%", x + 105, 98, 42, 28, 12, pal.second)

    shortcuts = [
        ("StudyHub", "Study", "graduation-cap"),
        ("TimerSet", "Focus", "hourglass"),
        ("AiSearch", "Assistant", "sparkles"),
        ("Clipboard", "Clipboard", "clipboard-list"),
    ]
    for idx, (target, short_label, _) in enumerate(shortcuts):
        c.button(
            target,
            10 + idx * 81,
            142,
            76,
            30,
            label=short_label,
            color=pal.text,
        )
