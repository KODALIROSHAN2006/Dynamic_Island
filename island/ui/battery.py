"""Shared beveled battery symbol and state colors for dashboard and notifications."""

from __future__ import annotations

import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

from .primitives import Surface


def battery_ink(c: Surface, plugged: bool, level: int) -> str:
    if level <= 20:
        return c.pal.danger if c.pal.is_dark else "#B92329"
    return c.pal.on if c.pal.is_dark else "#167D39"


def draw_battery(
    c: Surface, x: float, y: float, size: float, plugged: bool, level: int, age: float,
) -> None:
    level = max(0, min(100, level))
    ink = QColor(battery_ink(c, plugged, level))
    animate = c.u.motion and c.u.cfg.mode != "Economy"
    phase = min(1.0, max(0.0, age / 0.50)) if animate else 1.0
    fraction = (1.0 - (1.0 - phase) ** 3) * level / 100.0
    p = c.p
    p.save()
    p.translate(x, y)
    p.scale(size / 32.0, size / 32.0)
    frame = QPainterPath()
    frame.addRoundedRect(QRectF(-15, -7.6, 28.6, 15.2), 4.3, 4.3)
    metal = QLinearGradient(0, -7.6, 0, 7.6)
    metal.setColorAt(0.0, QColor("#F7FAFC"))
    metal.setColorAt(0.42, QColor("#BAC6D1"))
    metal.setColorAt(1.0, QColor("#718093"))
    p.fillPath(frame, metal)
    p.strokePath(frame, QPen(QColor("#A7B4C3"), 0.55))
    c.box(14.1, -3.9, 2.8, 7.8, "#A3B0BE", r=1.3)
    well = QPainterPath()
    well.addRoundedRect(QRectF(-12.9, -5.7, 24.4, 11.4), 2.7, 2.7)
    p.fillPath(well, QColor("#27313D"))
    if fraction > 0:
        fill = QLinearGradient(0, -5.7, 0, 5.7)
        fill.setColorAt(0.0, ink.lighter(145))
        fill.setColorAt(0.45, ink.lighter(118))
        fill.setColorAt(1.0, ink.darker(126))
        p.save()
        p.setClipPath(well, Qt.ClipOperation.IntersectClip)
        p.fillRect(QRectF(-12.9, -5.7, 24.4 * fraction, 11.4), fill)
        if plugged and animate:
            shine = min(4.0, 24.4 * fraction)
            xpos = -12.9 + (24.4 * fraction - shine) * ((time.monotonic() % 1.5) / 1.5)
            p.fillRect(QRectF(xpos, -5.2, shine, 10.4), QColor("#52FFFFFF"))
        p.restore()
    if plugged:
        bolt = QPainterPath(QPointF(1.0, -5.0))
        for px, py in ((-4.1, 0.7), (-0.6, 0.7), (-1.3, 5.0), (4.3, -0.8), (0.9, -0.8)):
            bolt.lineTo(px, py)
        bolt.closeSubpath()
        p.strokePath(bolt, QPen(QColor("#344253"), 0.65))
        p.fillPath(bolt, QColor("#FFF9DC"))
    p.restore()