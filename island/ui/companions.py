"""Procedural Bass mascot companion vector painter and theme-aware PointerLyric overlay."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QWidget

from ..core import theme as t
from ..core.mascot import MascotFrame
from . import resources as res


def paint_bass_companion(
    p: QPainter,
    cx: float,
    cy: float,
    frame: MascotFrame,
    accent: str = t.BLUE,
    pal: t.ThemePalette = t.DARK_PALETTE,
) -> None:
    """Draw compact minimalist procedural cat-companion face inside or next to pill."""
    p.save()
    bob_y = frame.head_bob * 2.2
    dx = frame.shake_x * 2.5
    p.translate(cx + dx, cy + bob_y)

    # Outer silhouette & ears
    ear_pen = QPen(
        QColor(pal.bass_outline), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap
    )
    p.setPen(ear_pen)
    p.setBrush(QColor(pal.bass_fill))

    left_ear = QPainterPath()
    left_ear.moveTo(-11, -3)
    left_ear.lineTo(-10 + frame.ear_flick * 1.5, -13)
    left_ear.lineTo(-3, -6)
    p.drawPath(left_ear)

    right_ear = QPainterPath()
    right_ear.moveTo(11, -3)
    right_ear.lineTo(10 + frame.ear_flick * 1.5, -13)
    right_ear.lineTo(3, -6)
    p.drawPath(right_ear)

    # Inner ear accent
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(accent))
    for sign in (-1, 1):
        inner = QPainterPath()
        inner.moveTo(sign * 9, -4)
        inner.lineTo(sign * 8.5, -10)
        inner.lineTo(sign * 4.5, -5.5)
        inner.closeSubpath()
        p.drawPath(inner)

    # Eyes
    eye_pen = QPen(QColor(pal.text), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(eye_pen)
    gx = frame.gaze * 1.6
    for sign in (-1, 1):
        ex = sign * 5.0 + gx
        if frame.expression in ("sleep", "blink"):
            p.drawArc(QRectF(ex - 2.5, -2, 5, 3), 0, -180 * 16)
        elif frame.expression in ("happy", "enjoy"):
            p.drawArc(QRectF(ex - 2.5, -2.5, 5, 3), 0, 180 * 16)
        else:
            p.setBrush(QColor(pal.text))
            p.drawEllipse(QPointF(ex, -1.0), 1.8, 2.2)

    # Mouth ("w" or yawn circle)
    p.setPen(QPen(QColor(pal.second), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if frame.expression == "yawn":
        p.drawEllipse(QPointF(0, 3.2), 2.1, 2.4)
    else:
        mouth = QPainterPath()
        mouth.moveTo(-3.2, 2.6)
        mouth.quadTo(-1.6, 4.6, 0, 2.8)
        mouth.quadTo(1.6, 4.6, 3.2, 2.6)
        p.drawPath(mouth)
    p.restore()


class PointerLyricOverlay(QWidget):
    """Frameless click-through capsule displaying the active lyric line beside the cursor."""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.text_line = ""
        self.progress = 0.0
        self.shape_mode = "Line"
        self.accent = t.BLUE
        self.pal = t.DARK_PALETTE

    def update_lyric(
        self,
        text: str,
        progress: float,
        shape_mode: str,
        cursor_pos: tuple[int, int] | None,
        accent: str = t.BLUE,
        pal: t.ThemePalette = t.DARK_PALETTE,
    ) -> None:
        if not text or shape_mode == "Off" or cursor_pos is None:
            if self.isVisible():
                self.hide()
            return
        self.text_line = text
        self.progress = max(0.0, min(1.0, progress))
        self.shape_mode = shape_mode
        self.accent = accent
        self.pal = pal

        metrics = res.cached_metrics(15, True)
        if shape_mode == "Column":
            w, h = 210, 88
        else:
            w = min(440, max(120, round(metrics.horizontalAdvance(text) + 34)))
            h = 36

        cx, cy = cursor_pos
        self.setGeometry(cx + 22, cy + 16, w, h)
        if not self.isVisible():
            self.show()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self.text_line:
            return
        with QPainter(self) as p:
            p.setRenderHints(QPainter.RenderHint.Antialiasing)
            rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
            p.setBrush(QColor(self.pal.surface_pill))
            p.setPen(QPen(QColor(self.accent), 1.0))
            radius = 16.0 if self.shape_mode == "Column" else self.height() / 2.0
            p.drawRoundedRect(rect, radius, radius)

            p.setFont(res.cached_font(15, True))
            p.setPen(QColor(self.pal.second))
            flags = (
                (Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap)
                if self.shape_mode == "Column"
                else (Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
            )
            text_rect = QRectF(14, 4, self.width() - 28, self.height() - 8)
            p.drawText(text_rect, int(flags), self.text_line)

            if self.progress > 0.0:
                p.save()
                p.setClipRect(QRectF(0, 0, self.width() * self.progress, self.height()))
                p.setPen(QColor(self.pal.text))
                p.drawText(text_rect, int(flags), self.text_line)
                p.restore()
