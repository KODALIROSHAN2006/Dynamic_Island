"""Offline, pixel-exact review of the five maintainer-supplied PNGs."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage, QKeyEvent, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QApplication

from .resources import resource_root
from .window import IslandWindow

REFERENCES = (('Music pill', 'preview-compact.png', '46fa0fbd3a08b4b08006e1d8ec75d72d7b1e9ea180f1dfda078c1e3ef1c81863'), ('Expanded player', 'preview-media.png', 'd941d83115b8fda3bbfa08c10fbae5db79ad6d02da2faf0059dd2dc3bc6a909a'), ('Expanded dashboard', 'preview-clock.png', 'f185af6953f72927e67801055407e2f182c5d36774f0e6717e7ebf4892c15af0'), ('Bluetooth disconnected', 'preview-bluetooth-disconnected.png', 'efb406bd7cc26f7f09da7d86b95e45baabc9fa5cc240daf56e2e5a2e543037e5'), ('Idle clock', 'preview-idle.png', 'b7a41c056329ba7b56d01a09b72624aff12c431c107f4b045af0cfc52df26e72'))


class ApprovedWindow(IslandWindow):
    """Use the native Island window, but show originals instead of simulated data."""

    def __init__(self, root: Path, first: int = 0) -> None:
        self._approved_index = first
        self._approved = QImage()
        super().__init__(root, live=False)
        self.frame.stop()
        self.shade.hide()
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, False)
        self._show_approved(first)
        self.show()
        self.activateWindow()
        self.setFocus()

    def _show_approved(self, index: int) -> None:
        self._approved_index = index % len(REFERENCES)
        label, name, digest = REFERENCES[self._approved_index]
        target = resource_root() / "docs" / "images" / name
        payload = target.read_bytes()
        if hashlib.sha256(payload).hexdigest() != digest:
            raise RuntimeError(f"Original image did not match: {label}")
        image = QImage.fromData(payload)
        if image.isNull():
            raise RuntimeError(f"Could not read original image: {label}")
        scale = self.devicePixelRatioF()
        image.setDevicePixelRatio(scale)
        self._approved = image
        self.setFixedSize(math.ceil(image.width() / scale), math.ceil(image.height() / scale))
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            work = screen.availableGeometry()
            self.move(work.center().x() - self.width() // 2, work.top() + 24)
        self.setWindowTitle(f"Dynamic Island · Original {self._approved_index + 1}/5 · {label}")
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.drawImage(QPointF(0, 0), self._approved)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.RightButton:
            self._show_approved(self._approved_index - 1)
        else:
            self._show_approved(self._approved_index + 1)
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        if key == Qt.Key.Key_Escape:
            QApplication.quit()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Backspace):
            self._show_approved(self._approved_index - 1)
        elif key in (Qt.Key.Key_Right, Qt.Key.Key_Space):
            self._show_approved(self._approved_index + 1)
        elif Qt.Key.Key_1 <= key <= Qt.Key.Key_5:
            self._show_approved(int(key) - int(Qt.Key.Key_1))
        event.accept()
