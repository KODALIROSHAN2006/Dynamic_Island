"""Render the maintainer's approved earbuds artwork with live device motion."""

from __future__ import annotations

import hashlib
from bisect import bisect_right
from collections import deque
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter

from ..core.earbud_notice import bud_pose
from .resources import resource_root

# Source rectangles in the maintainer's original 2x previews. Only the art is
# sampled: the application draws the actual device name and battery live.
POPUP_BUD_RECTS = (QRect(33, 32, 43, 69), QRect(84, 32, 43, 69))
CLOCK_BUDS_RECT = QRect(495, 203, 51, 38)



LOCAL_APPROVAL_DIGEST = "a2a40af2ae12579bc094b40b646654a3e7e248d775e04f3e1ffdce85d531e2a5"
LOCAL_APPROVAL_CROP = QRect(94, 34, 208, 196)
# The pinned private GIF fades after frame 86, before the notice closes.
# Keep its last fully visible artwork under the changing device metadata.
LAST_VISIBLE_CONNECTED_FRAME = 86
FIRST_FALLING_CONNECTED_FRAME = 6


@lru_cache(maxsize=2)
def _approved_frames(path: Path, modified_at: int) -> tuple[tuple[int, ...], tuple[QImage, ...]]:
    # Only load the maintainer-approved, digest-pinned GIF.
    if path.stat().st_size > 1_000_000 or hashlib.sha256(path.read_bytes()).hexdigest() != LOCAL_APPROVAL_DIGEST:
        return (), ()
    decoder = QImageReader(str(path))
    if decoder.imageCount() != 99 or (decoder.size().width(), decoder.size().height()) != (1100, 276):
        return (), ()
    ends, frames = [], []
    running = 0
    for _ in range(decoder.imageCount()):
        frame = decoder.read()
        if frame.isNull():
            return (), ()
        frames.append(frame.copy(LOCAL_APPROVAL_CROP))
        running += max(20, decoder.nextImageDelay())
        ends.append(running)
    return tuple(ends), tuple(frames)


def _connected_animation(preference_path: object, *, bundled: bool = True) -> tuple[tuple[int, ...], tuple[QImage, ...]]:
    candidates = []
    if isinstance(preference_path, Path):
        candidates.append(preference_path.parent / "connected-approval.gif")
    if bundled:
        candidates.append(resource_root() / "assets" / "approved-connected-animation.gif")
    for gif in candidates:
        try:
            ends, frames = _approved_frames(gif, gif.stat().st_mtime_ns)
        except OSError:
            continue
        if frames:
            return ends, frames
    return (), ()


def local_connected_duration(preference_path: Path, *, bundled: bool = False) -> float | None:
    ends, _ = _connected_animation(preference_path, bundled=bundled)
    return (ends[-1] - ends[FIRST_FALLING_CONNECTED_FRAME - 1]) / 1000.0 if ends else None


def connected_frame_index(ends: tuple[int, ...], age: float | None) -> int:
    last_visible = min(len(ends) - 1, LAST_VISIBLE_CONNECTED_FRAME)
    if age is None:
        return min(last_visible, len(ends) // 2)
    lead_in = ends[FIRST_FALLING_CONNECTED_FRAME - 1]
    return min(last_visible, bisect_right(ends, lead_in + max(0.0, age) * 1000.0))


def draw_local_connected(painter: QPainter, preference_path: object, age: float | None) -> bool:
    """Use the approved GIF artwork only; actual status labels remain native."""
    ends, frames = _connected_animation(preference_path)
    if not frames:
        return False
    index = connected_frame_index(ends, age)
    painter.save()
    try:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        # The GIF already contains its own entrance. Do not fade it in twice.
        painter.setOpacity(1.0)
        painter.drawImage(QRectF(8.3, 1.0, 69.2, 61.5), frames[index])
    finally:
        painter.restore()
    return True


@lru_cache(maxsize=3)
def approved_art(preview: str, index: int = 0) -> QImage:
    """Read approved pixels; clear only the black canvas connected to the edge."""
    picture = QImage(str(resource_root() / "docs" / "images" / (preview + ".png")))
    if picture.isNull():
        return picture
    rect = CLOCK_BUDS_RECT if preview == "preview-clock" else POPUP_BUD_RECTS[index]
    source = picture.copy(rect).convertToFormat(QImage.Format.Format_ARGB32)
    w, h = source.width(), source.height()
    border = deque([(x, y) for x in range(w) for y in (0, h - 1)])
    border.extend((x, y) for x in (0, w - 1) for y in range(1, h - 1))
    seen: set[tuple[int, int]] = set()
    while border:
        x, y = border.popleft()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        seen.add((x, y))
        color = source.pixelColor(x, y)
        if color.alpha() and color.rgb() != 0xFF000000:
            continue
        source.setPixel(x, y, 0)
        border.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return source


def draw_clock_badge(painter: QPainter) -> bool:
    """Paint the exact approved dashboard symbol, leaving status data live."""
    art = approved_art("preview-clock")
    if art.isNull():
        return False
    painter.drawImage(QRectF(-12.5, -9.5, 25.5, 19), art)
    return True


def draw_device(
    painter: QPainter, age: float | None, low: bool, *,
    x: float = 40.0, y: float = 33.0, scale: float = 1.0,
    dark: bool = True, tile: bool = True,
) -> None:
    """Animate the two approved earbud cutouts without changing either image."""
    painter.save()
    try:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.translate(x, y)
        painter.scale(scale, scale)
        for index, right in enumerate((False, True)):
            pose = bud_pose(age, right)
            if not pose.opacity:
                continue
            art = approved_art("preview-bluetooth-disconnected", index)
            if art.isNull():
                continue
            painter.save()
            try:
                painter.translate(pose.x + (2.75 if right else -2.75), pose.y)
                painter.rotate(pose.angle)
                painter.scale(pose.width_scale, 1.0)
                painter.setOpacity(painter.opacity() * pose.opacity)
                painter.drawImage(QRectF(-10.75, -17.25, 21.5, 34.5), art)
            finally:
                painter.restore()
        if tile and low:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#FF827B" if dark else "#BC2B32"))
            painter.drawEllipse(QRectF(20, 13, 4.2, 4.2))
    finally:
        painter.restore()
