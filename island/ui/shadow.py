"""Qt-native blurred drop-shadow backdrop adapting shadow opacity for Light and Dark modes."""

from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QPainter,
    QPaintEvent,
    QPixmap,
)
from PySide6.QtWidgets import (
    QGraphicsBlurEffect,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QWidget,
)

from ..core import theme as t

SHADOW_FLAGS = (
    Qt.WindowType.Tool
    | Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
    | Qt.WindowType.NoDropShadowWindowHint
    | Qt.WindowType.WindowTransparentForInput
    | Qt.WindowType.WindowDoesNotAcceptFocus
)


def _render_blurred_shadow(
    width: int, height: int, island_height: int, alpha: int = 122
) -> QPixmap:
    """Render a soft Gaussian-blurred rounded pill shadow using native Qt graphics effects."""
    source = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    source.fill(Qt.GlobalColor.transparent)
    radius = min(float(t.RADIUS), island_height / 2.0)

    with QPainter(source) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(15, 23, 42, alpha))
        p.drawRoundedRect(
            QRectF(40.0, 40.0, float(width - 80), float(height - 80)),
            radius,
            radius,
        )

    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(QPixmap.fromImage(source))
    effect = QGraphicsBlurEffect()
    effect.setBlurRadius(24.0)
    effect.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    item.setGraphicsEffect(effect)
    scene.addItem(item)

    output = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    output.fill(Qt.GlobalColor.transparent)
    with QPainter(output) as painter:
        scene.render(
            painter,
            QRectF(0.0, 0.0, float(width), float(height)),
            QRectF(0.0, 0.0, float(width), float(height)),
        )
    return QPixmap.fromImage(output)


class ShadowWindow(QWidget):
    """Non-interactive translucent drop shadow synchronized beneath the Dynamic Island."""

    def __init__(self) -> None:
        super().__init__(None, SHADOW_FLAGS)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._cache = QPixmap()
        self._cache_key: tuple[int, int, int] | None = None

    def sync(self, rect: QRect, alpha: int = 122) -> None:
        geo = rect.adjusted(-40, -32, 40, 48)
        key = (geo.width(), geo.height(), alpha)
        if geo == self.geometry() and key == self._cache_key and self.isVisible():
            return
        self.setGeometry(geo)
        if key != self._cache_key:
            self._cache_key = key
            self._cache = _render_blurred_shadow(
                geo.width(), geo.height(), rect.height(), alpha=alpha
            )
        if not self.isVisible():
            self.show()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            p.drawPixmap(0, 0, self._cache)
