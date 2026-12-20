"""Idle clock and expanded IdleBig dashboard renderer with Light/Dark Apple tokens."""

from __future__ import annotations

import time
from functools import lru_cache

from PySide6.QtCore import QDateTime, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QPixmap

from ...core import theme as t
from ...core.strings import LABELS as S
from .. import earbuds
from .. import resources as res
from ..battery import battery_ink, draw_battery
from ..primitives import Surface

PANEL_INSET = 16
STATUS_LEFT = 234
STATUS_ICON_X = 260
STATUS_VALUE_LEFT = 278


def _status_text(c: Surface, text: str, center_y: float, size: int, color: str) -> None:
    c.text(
        text,
        STATUS_VALUE_LEFT,
        center_y - 12,
        c.w - PANEL_INSET - STATUS_VALUE_LEFT,
        24,
        size,
        color,
        align="right",
        fit=True,
    )


def _battery_meter(c: Surface, plugged: bool, level: int) -> None:
    draw_battery(c, STATUS_ICON_X, 80, 30, plugged, level, time.monotonic() - c.u.changed)
    _status_text(c, f"{level}%", 80, 15, battery_ink(c, plugged, level))



def _earbud_pair(c: Surface, cx: float, cy: float, color: str | None = None) -> None:
    """Draw crisp mirrored white earbuds with rounded shells and short stems."""
    for side in (-1, 1):
        c.p.save()
        c.p.translate(cx + side * 4.35, cy)
        c.p.scale(-side, 1.0)
        stem = QPainterPath(QPointF(-1.45, -0.5))
        stem.lineTo(1.05, -0.8)
        stem.lineTo(1.0, 5.3)
        stem.quadTo(1.0, 6.15, 0.1, 6.15)
        stem.lineTo(-0.6, 6.15)
        stem.quadTo(-1.45, 6.15, -1.45, 5.35)
        stem.closeSubpath()
        shell = QPainterPath(QPointF(-0.5, -6.2))
        shell.cubicTo(-2.75, -6.25, -3.6, -4.65, -3.6, -3.0)
        shell.cubicTo(-3.6, -1.0, -2.2, 0.25, -0.6, 0.4)
        shell.cubicTo(1.35, 0.65, 2.9, -0.8, 3.25, -2.4)
        shell.cubicTo(3.65, -4.35, 1.3, -6.15, -0.5, -6.2)
        shell.closeSubpath()
        if color:
            c.p.fillPath(stem, QColor(color))
            c.p.fillPath(shell, QColor(color))
        else:
            shade = QLinearGradient(-3.5, -5.5, 3.0, 4.5)
            shade.setColorAt(0.0, QColor("#FFFFFF"))
            shade.setColorAt(0.52, QColor("#F8F9FB"))
            shade.setColorAt(1.0, QColor("#C6CDD6"))
            edge = QColor("#696D79" if c.pal.is_dark else "#868D9B")
            c.p.strokePath(stem, QPen(edge, 0.65))
            c.p.fillPath(stem, shade)
            c.p.strokePath(shell, QPen(edge, 0.65))
            c.p.fillPath(shell, shade)
            c.p.save()
            c.p.translate(1.85, -2.4)
            c.p.rotate(35)
            c.box(-0.49, -1.25, 0.98, 2.5, "#656C76", r=0.49)
            c.p.restore()
            c.box(-2.25, -4.8, 1.5, 0.58, "#A2AAB3", r=0.29)
            c.box(-2.7, -4.0, 0.55, 1.6, "#E7EDF4", r=0.275)
        c.p.restore()



def audio_device_glyph(name: str, form_factor: int | None) -> str:
    """Prefer recognizable earbud names, then Windows' Core Audio category."""
    label = name.casefold()
    if any(word in label for word in ("airpod", "earbud", "buds", "in-ear", "earphone", "tws")):
        return "earbuds"
    if any(word in label for word in ("speaker", "soundbar", "soundlink", "jbl flip", "jbl charge", "jbl go")):
        return "speaker"
    if form_factor == 1:
        return "speaker"
    return "headphones"


@lru_cache(maxsize=3)
def _device_art(glyph: str) -> QPixmap:
    return QPixmap(str(res.resource_root() / "assets" / f"orbit-device-{glyph}.png"))


def _device_badge(c: Surface, glyph: str, muted: bool = False) -> None:
    if not muted and glyph == "earbuds" and earbuds.draw_clock_badge(c.p):
        return
    if not muted:
        art = _device_art(glyph)
        if not art.isNull():
            c.p.drawPixmap(QRectF(-12, -12, 24, 24), art, QRectF(art.rect()))
            return
    ink = "#A5AFBD" if muted else "#FFFFFF"
    if glyph == "earbuds":
        c.p.save()
        c.p.scale(1.5, 1.5)
        _earbud_pair(c, 0, 0, ink if muted else None)
        c.p.restore()
    else:
        edge = QColor("#8791A1")
        porcelain = QLinearGradient(-8.0, -8.0, 8.0, 9.0)
        porcelain.setColorAt(0.0, QColor("#FFFFFF"))
        porcelain.setColorAt(0.32, QColor("#F7F9FC"))
        porcelain.setColorAt(0.74, QColor("#D1D9E4"))
        porcelain.setColorAt(1.0, QColor("#A5B3C7"))

        def shell(x: float, y: float, w: float, h: float, radius: float) -> None:
            shape = QPainterPath()
            shape.addRoundedRect(QRectF(x, y, w, h), radius, radius)
            c.p.strokePath(shape, QPen(edge, 0.55))
            c.p.fillPath(shape, porcelain)

        if glyph == "speaker":
            shell(-7.4, -9.7, 14.8, 19.4, 5.3)
            body = QPainterPath()
            body.addRoundedRect(QRectF(-6.35, -6.5, 12.7, 13.75), 3.4, 3.4)
            knit = QLinearGradient(-6.35, 0.0, 6.35, 0.0)
            knit.setColorAt(0.0, QColor("#B0BDCF"))
            knit.setColorAt(0.38, QColor("#EDF1F6"))
            knit.setColorAt(0.70, QColor("#D9E1EB"))
            knit.setColorAt(1.0, QColor("#A6B4C7"))
            c.p.fillPath(body, knit)
            c.p.save()
            c.p.setClipPath(body)
            for row in range(8):
                for column in range(8):
                    x = -6.2 + column * 1.65 + (0.75 if row % 2 else 0)
                    y = -6.1 + row * 1.8
                    c.box(x, y, 0.52, 0.52, "#8392A5", r=0.26)
            c.p.restore()
            c.box(-4.55, -8.9, 9.1, 1.7, "#F8FAFC", r=0.85)
            c.box(-1.25, -8.3, 2.5, 0.44, "#A0AEC1", r=0.22)
            c.box(-4.4, 8.2, 8.8, 0.65, "#F3F6FA", r=0.32)
        else:
            arch = QPainterPath(QPointF(-7.6, 1.6))
            arch.cubicTo(-8.4, -11.9, 8.4, -11.9, 7.6, 1.6)
            c.p.strokePath(arch, QPen(edge, 4.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            c.p.strokePath(arch, QPen(QColor("#F2F6FC"), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            c.p.strokePath(arch.translated(0.0, 0.5), QPen(QColor("#BCC8D7"), 0.55))
            for side in (-1, 1):
                c.p.save()
                c.p.translate(6.45 * side, 3.8)
                c.p.rotate(-side * 8.0)
                shell(-3.0, -3.4, 6.0, 9.1, 2.55)
                c.box(-2.1, -2.7, 4.2, 7.75, "#A8B6C8", r=1.95)
                c.box(-1.62, -1.93, 3.24, 6.37, "#E2E8F0", r=1.55)
                c.box(-1.24, -1.4, 0.64, 4.3, "#F7F9FC", r=0.32)
                c.p.restore()



def render_clock(c: Surface, small: bool) -> None:
    u = c.u
    pal = c.pal
    if small and u.cfg.mode == "Game":
        c.text(u.game_stats, 8, 0, c.w - 16, 36, 13, pal.text, fit=True)
        return
    now = QDateTime.currentDateTime()
    locale = res.english_locale()
    hour = now.time().hour()
    digits = f"{hour % 12 or 12}:{now.time().minute():02}"
    suffix = S["PM"] if hour >= 12 else S["AM"]
    main = c.font(19 if small else 48)
    little = c.font(11 if small else 20, False)
    spacing = res.cached_metrics(19 if small else 48).horizontalAdvance(digits) + (
        4 if small else 6
    )
    pill_span = c.w if small else STATUS_LEFT - 12
    margin = (
        pill_span
        - spacing
        - res.cached_metrics(11 if small else 20, False).horizontalAdvance(suffix)
    ) / 2.0
    for label, font, x in [
        (digits, main, margin),
        (suffix, little, margin + spacing),
    ]:
        c.p.setFont(font)
        c.p.setPen(QColor(pal.text))
        c.p.drawText(QPointF(x, 25 if small else 68), label)

    if small:
        return

    c.text(
        locale.toString(now.date(), "dddd, d MMMM"),
        PANEL_INSET,
        81,
        STATUS_LEFT - 12 - 2 * PANEL_INSET,
        28,
        16,
        pal.second,
        fit=True,
    )
    coord = u.coordinator
    row = coord.forecast.get("current", {})
    temperature = row.get("temperature_2m")
    temp = f"{round(temperature)}\u00B0" if isinstance(temperature, (float, int)) else "\u2014"
    size = 23
    width = res.cached_metrics(size).horizontalAdvance(temp) + 3.0
    weather_width = c.w - PANEL_INSET - STATUS_LEFT
    center = STATUS_LEFT + weather_width / 2
    icon_size = 21
    icon_gap = 4
    left = center - (width + icon_gap + icon_size) / 2
    c.hit("Weather", STATUS_LEFT, 8, weather_width, 52)
    c.text(temp, left, 9, width, 31, size, pal.text, fit=True)
    c.glyph(
        res.sky(
            row.get("weather_code"), bool(row.get("is_day", 7 <= hour < 18))
        ),
        left + width + icon_gap + icon_size / 2,
        25,
        icon_size,
        weather=True,
    )
    c.text(
        u.cfg.place.name if u.cfg.place else S["Local"],
        STATUS_LEFT,
        39,
        weather_width,
        19,
        13,
        pal.second,
        fit=True,
    )
    headset = coord.display_headset
    if coord.system.charge is not None:
        _battery_meter(c, *coord.system.charge)
    else:
        c.glyph("battery", STATUS_ICON_X, 80, 20, pal.second)
        _status_text(c, "Unavailable", 80, 11, pal.second)
    c.divider(244, 96, c.w - PANEL_INSET - 244)
    if headset is None:
        c.glyph("bluetooth-off", STATUS_ICON_X, 110, 20, pal.second)
        _status_text(c, "Not connected", 110, 11, pal.second)
    else:
        device_name, pct = headset
        age = time.monotonic() - u.earbuds_reveal_at
        p = min(1.0, max(0.0, age / 0.42)) if u.motion and u.cfg.mode != "Economy" else 1.0
        spring = 1.0 + 2.4 * (p - 1.0) ** 3 + 1.4 * (p - 1.0) ** 2
        c.p.save()
        c.p.translate(STATUS_ICON_X, 110 + 3 * (1 - spring))
        c.p.scale(0.88 + 0.12 * spring, 0.88 + 0.12 * spring)
        c.p.setOpacity(0.45 + 0.55 * min(1.0, p * 2.5))
        _device_badge(c, audio_device_glyph(device_name, coord.output.form_factor))
        c.p.restore()
        label = f"{pct}%" if pct is not None else "Battery n/a"
        _status_text(
            c, label, 110, 14 if pct is not None else 11,
            pal.text if pct is not None else pal.second,
        )

    accent = t.resolve_accent(u.cfg.accent, dark=pal.is_dark)
    has_query = bool(u.search_input.text().strip())
    c.box(14, 132, c.w - 28, 38, pal.input_bg, r=19, border=pal.hairline)
    c.glyph("search", 32, 151, 18, pal.second)
    send_x = c.w - 46
    send_active = c.hit("ai_submit", send_x, 136, 30, 30)
    send_fill = accent if has_query else pal.press if send_active else pal.fill
    send_ink = t.contrast_ink(accent) if has_query else pal.tertiary
    c.box(send_x, 136, 30, 30, send_fill, r=15)
    cx = send_x + 15.0
    plane = QPainterPath(QPointF(cx - 6.0, 150.5))
    plane.lineTo(cx + 6.5, 145.5)
    plane.lineTo(cx + 2.0, 157.5)
    plane.lineTo(cx - 0.7, 152.5)
    plane.closeSubpath()
    plane.moveTo(cx - 0.7, 152.5)
    plane.lineTo(cx + 6.5, 145.5)
    c.p.strokePath(plane, QPen(QColor(send_ink), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
