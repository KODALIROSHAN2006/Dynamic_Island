"""Merged Timer & Pomodoro setup, compact countdown, expanded timer, and finished alert renderers."""

from __future__ import annotations

import math
import time

from PySide6.QtCore import QRectF

from ...core import theme as t
from ...core.strings import LABELS as S
from .. import resources as res
from ..primitives import Surface
from .common import duration, shift


def render_timer(c: Surface, view: str) -> None:
    u = c.u
    pal = c.pal
    accent = t.resolve_accent(u.cfg.accent, dark=pal.is_dark)
    pomo = u.pomodoro

    if view == "TimerSet":
        back_active = c.hit("Back", 14, 8, 30, 30)
        c.box(
            14,
            8,
            30,
            30,
            pal.press if back_active else pal.fill,
            15,
            border=pal.hairline if not pal.is_dark else None,
        )
        c.glyph("chevron-left", 29, 23, 16, pal.text)
        c.text(S["Timer"], 52, 8, c.w - 66, 30, 16, pal.text, align="left")

        c.button("Subtract", 14, 46, 44, 38, icon="minus", color=pal.text)
        c.text(f"{u.minutes:02}:00", 66, 44, c.w - 132, 42, 30, pal.text)
        c.button("Add", c.w - 58, 46, 44, 38, icon="plus", color=pal.text)

        gap = 8.0
        btn_w = (c.w - 28.0 - gap * 2.0) / 3.0
        for i, n in enumerate((5, 10, 25)):
            bx = 14.0 + i * (btn_w + gap)
            selected = u.minutes == n
            active = c.hit(f"minute:{n}", bx, 96, btn_w, 32)
            c.box(
                bx,
                96,
                btn_w,
                32,
                pal.press if active else pal.fill,
                11,
                border=pal.hairline if not pal.is_dark else None,
            )
            label = f"{n} min"
            if selected:
                c.glyph("check", bx + 18, 112, 13, accent)
                c.text(label, bx + 29, 96, btn_w - 35, 32, 13, pal.text, align="left", fit=True)
            else:
                c.text(label, bx + 6, 96, btn_w - 12, 32, 13, pal.second, fit=True)

        act_gap = 8.0
        act_w = (c.w - 28.0 - act_gap) / 2.0
        c.button(
            "Start",
            14,
            140,
            act_w,
            36,
            label=S["Start"],
            color=t.contrast_ink(accent),
            fill_color=accent,
        )
        c.button(
            "StartPomodoro",
            14.0 + act_w + act_gap,
            140,
            act_w,
            36,
            label="Pomodoro 25/5",
            color=pal.text,
        )
        return

    if view == "Finished":
        age = time.monotonic() - u.finished
        if u.motion and not u.cfg.dnd:
            c.p.translate(shift(age), 0.0)
        res.draw_ring(c.p, QRectF(19, 13, 50, 50), 1.0, pal.danger)
        c.glyph("hourglass", 44, 38, 24, pal.danger)
        c.box(41, 41, 6, 4, pal.danger, 1)
        c.text(u.finished_title or S["Finish"], 84, 12, 210, 30, 19, pal.text, align="left", fit=True)
        c.text("Start 5 min break" if pomo.mode=="pomodoro" and pomo.phase!="focus" else S["Dismiss"], 84, 42, 210, 20, 13, pal.second, "left")
        return

    remaining = u.timer.left()
    sec = remaining if u.motion else float(math.ceil(remaining))
    fraction = sec / max(1.0, u.timer.total)
    color = t.heat(sec) if pal.is_dark or sec <= 10 else pal.amber
    large = view == "TimerBig"
    paused = u.timer.end is None
    if large:
        c.button("Stop", 18, 18, 56, 56, " ")
        c.box(35, 35, 22, 22, color, 5)
        c.hit("Toggle", 86, 18, 56, 56)
        c.box(86, 18, 56, 56, pal.surface_card_solid, 28)
        c.glyph("play" if paused else "pause", 114, 46, 24, color)
        c.box(158, 19, 2, 54, pal.track, 1)

    c.p.save()
    if paused:
        c.p.setOpacity(0.6)
    elif u.motion and sec <= 10:
        c.p.setOpacity(0.85 + 0.15 * math.cos(math.tau * sec))
    res.draw_ring(
        c.p,
        QRectF(86, 18, 56, 56) if large else QRectF(10, 4, 30, 30),
        fraction,
        color,
    )
    if not large:
        c.p.save()
        c.p.translate(25.0, 19.0)
        if u.motion:
            c.p.rotate(
                180.0 * min(0.0, (time.monotonic() - u.started) / 0.4 - 1.0)
            )
        c.glyph("hourglass", 0, 0, 16, color)
        c.box(-2, -5, 4, 3 * fraction, color, 1)
        c.box(-2, 2 + 3 * fraction, 4, 3 * (1 - fraction), color, 1)
        c.p.restore()
    if large and pomo.mode == "pomodoro":
        phase_txt = "Focus" if pomo.phase == "focus" else "Short Break" if pomo.phase == "short" else "Long Break"
        c.text(f"{phase_txt} · #{pomo.completed_focus + 1}", 174, 8, 133, 14, 10, pal.second, fit=True)
    c.text(
        duration(remaining, large),
        174 if large else 52,
        14 if (large and pomo.mode == "pomodoro") else 0,
        133 if large else 78,
        c.h - (14 if (large and pomo.mode == "pomodoro") else 0),
        38 if (large and pomo.mode == "pomodoro") else (42 if large else 21),
        color,
        fit=True,
    )
    c.p.restore()
