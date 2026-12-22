"""Transient notice, toast, volume/brightness HUD, and Bluetooth headset renderers."""

from __future__ import annotations

import time

from PySide6.QtGui import QFontMetricsF

from ...core.earbud_notice import (
    bluetooth_device_icon,
    bluetooth_display_name,
    charge_progress,
)
from .. import earbuds
from .. import resources as res
from ..battery import battery_ink, draw_battery
from ..primitives import Surface


def render_notice(c: Surface, view: str) -> None:
    u = c.u
    pal = c.pal
    coord = u.coordinator
    note = coord.notice
    if not note:
        return

    if view in ("Volume", "Brightness"):
        volume = view == "Volume"
        level = coord.output.level if volume else coord.light or 0
        symbol = ("volume-x" if coord.output.mute else "volume-2") if volume else "sun"
        c.glyph(symbol, 25, 19, color=pal.text)
        if volume:
            c.hit("Mute", 7, 5, 36, 28)
        c.box(49, 16, 138, 6, pal.track, 3)
        c.box(49, 16, 138 * level / 100, 6, pal.accent, 3)
        c.text(f"{level}%", 195, 3, 48, 32, 13, pal.text)
    elif view == "Charge" and (coord.system.charge is not None or note.detail.endswith("%")):
        plugged, level = coord.system.charge or (False, 0)
        if note.detail.endswith("%") and note.detail[:-1].isdigit():
            level = int(note.detail[:-1])
        draw_battery(c, 38, c.h / 2.0, 36, plugged, level, time.monotonic() - note.start)
        c.text(note.title, 64, 0, c.w - 150, c.h, 14, pal.text, align="left", fit=True)
        c.text(f"{level}%", c.w - 78, 0, 62, c.h, 19, battery_ink(c, plugged, level), "right")
    elif view == "Headset" and coord.headset:
        name, pct = coord.headset
        label = bluetooth_display_name(name)
        icon = getattr(note, "device_icon", "") or bluetooth_device_icon(name)
        low = pct is not None and pct <= 20
        ink = pal.danger if low else pal.on
        age = max(0.0, time.monotonic() - note.start) if u.motion else None
        name_x = 78
        right_padding = 88 if pct is not None or icon == "earbuds" else 16
        c.text(label, name_x, 0, c.w - name_x - right_padding, c.h, 17, pal.text, "center")
        if icon == "earbuds" and pal.is_dark and earbuds.draw_local_connected(c.p, getattr(u, "path", None), age):
            if pct is None:
                c.text("Battery n/a", c.w - 92, 14, 74, 33, 11, pal.second, "right", fit=True)
            else:
                c.text(f"{pct}%", c.w - 92, 13, 71, 25, 19, ink, "right", fit=True)
                fill = min(100, max(0, pct)) / 100.0
                c.box(c.w - 51, 41, 28, 7, pal.track, 3.5)
                if fill:
                    c.box(c.w - 51, 41, 28 * fill, 7, ink, min(3.5, 14 * fill))
        elif icon == "earbuds":
            earbuds.draw_device(c.p, age, low, dark=pal.is_dark)
            if pct is None:
                c.text("Battery n/a", c.w - 82, 15, 68, 34, 11, pal.second, "right", fit=True)
            else:
                c.text(f"{pct}%", c.w - 82, 12, 68, 22, 17, ink, "right")
                charge = max(0, min(100, pct)) * charge_progress(age) / 25.0
                for i in range(4):
                    x = c.w - 58.0 + 11 * i
                    c.box(x, 40, 8, 5, pal.track, 2.5)
                    fill = max(0.0, min(1.0, charge - i))
                    if fill > 0:
                        c.box(x, 40, 8 * fill, 5, ink, min(2.5, 4 * fill))
        else:
            res.draw_device(c.p, icon, 39, 32, 1.0, age if age is not None else 10.0, dark=pal.is_dark)
            if pct is not None:
                c.text(f"{pct}%", c.w - 96, 13, 76, 24, 20, ink, "right")
                c.box(c.w - 51, 41, 29, 8, pal.track, 3)
                progress = min(1.0, age * 3.0) if age is not None else 1.0
                c.box(c.w - 50, 42, 27 * pct / 100 * progress, 6, ink, 2)
    elif view == "Disconnected":
        resume = bool(coord.paused_source and coord.paused_source == coord.track)
        icon = getattr(note, "device_icon", "") or bluetooth_device_icon(note.detail)
        x = 72
        if icon == "earbuds":
            earbuds.draw_device(c.p, None, False, x=40, y=33, dark=pal.is_dark, tile=False)
        else:
            res.draw_device(c.p, icon, 40, 33, 0.86, 10.0, dark=pal.is_dark)
        width = float((206 if resume else c.w - 16) - x)
        c.text(note.title, x, 11, width, 24, 14, fit=True)
        c.text(bluetooth_display_name(note.detail), x, 35, width, 21, 12, pal.second, fit=True)
        if resume:
            c.button("Resume", 214, 16, 96, 36)
    else:
        x, width = 16.0, float(c.w - 32)
        if view == "Toast" and not u.cover.isNull():
            # Center the artwork and the two-line text block together.
            width = min(
                c.w - 94,
                max(
                    QFontMetricsF(c.font(16)).horizontalAdvance(note.title),
                    QFontMetricsF(c.font(13)).horizontalAdvance(note.detail),
                )
                + 6,
            )
            x = (c.w - width - 68) / 2
            c.image(x, (c.h - 56) / 2, 56, 56, u.cover)
            x += 68
        if note.detail and c.h >= 58:
            top = (c.h - 47) / 2
            c.text(note.title, x, top, width, 26, 16, fit=True)
            c.text(note.detail, x, top + 26, width, 21, 13, pal.second, fit=True)
        else:
            c.text(
                (note.title + " " + note.detail).strip(), x, 0, width, c.h, 14, fit=True
            )
