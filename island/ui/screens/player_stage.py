"""Quiet directional motion on the expanded player's black canvas."""
from __future__ import annotations

import math
from random import Random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from ..primitives import Surface

_rng = Random(1420)
_PARTICLES = tuple((_rng.random(), _rng.random(), _rng.random(), _rng.random()) for _ in range(29))


def tint(color: QColor, alpha: int) -> QColor:
    copy = QColor(color)
    copy.setAlpha(max(0, min(255, alpha)))
    return copy


def _falloff(value: float) -> float:
    return math.pow(math.sin(math.pi * max(0.0, min(1.0, value))), 0.60)


def paint_player_stage(c: Surface, style: str, accent: str, phase: float) -> None:
    """Paint localized light only; playback position drives smooth pause/resume."""
    w, h = float(c.w), float(c.h)
    bounds = QRectF(0, 0, w, h)
    p = c.p
    p.save()
    p.fillRect(bounds, QColor("#000000"))
    primary = QColor(accent)
    hue = max(0, primary.hsvHue())
    primary = QColor.fromHsv(hue, 152, 244)
    cool = QColor.fromHsv((hue + 22) % 360, 80, 255)
    white = QColor("#F1F5FF")
    amber = QColor("#FFAB60")
    amber_core = QColor("#FFE9B7")

    def halo(x: float, y: float, radius: float, color: QColor, opacity: int, softness: float = 0.34) -> None:
        g = QRadialGradient(QPointF(x, y), radius)
        g.setColorAt(0, tint(color, opacity))
        g.setColorAt(0.40, tint(color, int(opacity * softness)))
        g.setColorAt(1, tint(color, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(x, y), radius, radius)

    if style == "Nebula Haze":
        violet = QColor("#7156D5")
        blue = QColor("#386DDF")
        teal = QColor("#269DAC")
        layers = (
            (0.31, 0.58, 0.41, 0.39, 0.071, 0.8, -13, violet, 90),
            (0.66, 0.45, 0.36, 0.49, 0.054, 2.6, 18, blue, 78),
            (0.49, 0.67, 0.31, 0.26, 0.097, 4.2, -22, teal, 65),
        )
        for x, y, size, flatten, speed, offset, angle, tint_color, opacity in layers:
            sweep = phase * speed + offset
            p.save()
            p.translate(w * (x + 0.14 * math.sin(sweep)), h * (y + 0.12 * math.cos(sweep * 0.79)))
            p.rotate(angle + 7 * math.sin(sweep * 0.66))
            p.scale(1.0, flatten)
            halo(0, 0, w * size, tint_color, round(opacity * (0.90 + 0.10 * math.cos(sweep))), softness=0.49)
            p.restore()
    else:
        rising = style == "Rising Embers"
        count = 23 if rising else 29
        for xseed, stagger, depth, twist in _PARTICLES[:count]:
            rate = 0.055 + depth * 0.095
            life = (stagger + phase * rate) % 1.0
            speed_scale = 0.65 + depth * 1.30
            x = w * (0.035 + 0.93 * xseed) + math.sin(life * 5 + twist * 6) * (2 + 9 * depth)
            y = (h + 24 - (h + 48) * life) if rising else (-24 + (h + 48) * life)
            trail = (3 + 16 * depth) * speed_scale
            tail = QPointF(x + (3 if rising else -2), y + trail if rising else y - trail)
            color, core = (amber, amber_core) if rising else (cool, white)
            head = QPointF(x, y)
            opacity = round((55 + 156 * depth) * _falloff(life))
            if opacity < 8:
                continue
            tip = 0.52 + depth * 1.22
            streak = QLinearGradient(tail, head)
            streak.setColorAt(0.0, tint(color, 0))
            streak.setColorAt(0.76, tint(color, round(opacity * 0.31)))
            streak.setColorAt(1.0, tint(color, round(opacity * 0.66)))
            p.setPen(QPen(QBrush(streak), 0.55 + depth * 0.55))
            p.drawLine(tail, head)
            if depth > 0.72:
                halo(x, y, 4.4 + 3.8 * depth, color, round(opacity * 0.60))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(tint(core, opacity))
            if not rising and depth > 0.76:
                arm = tip * 2.1
                spark = QPainterPath(QPointF(x - arm, y))
                for dx, dy in ((-.3,-.23),(0,-1),(.3,-.23),(1,0),(.3,.23),(0,1),(-.3,.23)):
                    spark.lineTo(x + dx * arm, y + dy * arm)
                spark.closeSubpath()
                p.drawPath(spark)
            else:
                p.drawEllipse(head, tip, tip)

    # A faint neutral veil keeps the few bright marks from cutting through the controls.
    fade = QLinearGradient(0, h * 0.48, 0, h)
    fade.setColorAt(0, QColor(0, 0, 0, 0))
    fade.setColorAt(1, QColor(0, 0, 0, 53))
    p.fillRect(bounds, fade)
    p.restore()
