"""Vector icons, native Qt progress rings, cached typography, and theme-aware device graphics."""

from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QLocale, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ..core import theme as t


def resource_root() -> Path:
    """Resolve package/bundle root across source runs and frozen builds."""
    frozen_base = getattr(sys, "_MEIPASS", None)
    if frozen_base:
        return Path(frozen_base)
    return Path(__file__).resolve().parent.parent.parent


@lru_cache(maxsize=9)
def weather_art(name: str) -> QPixmap:
    alias = {"snowflake": "cloud-snow", "cloud-drizzle": "cloud-rain"}.get(name, name)
    return QPixmap(str(resource_root() / "assets" / f"orbit-weather-{alias}.png"))


def _load_icon_paths() -> dict[str, str]:
    candidates = [
        Path(__file__).resolve().parent.parent / "core" / "icons.json",
        resource_root() / "island" / "core" / "icons.json",
    ]
    for path in candidates:
        if path.is_file():
            return dict(json.loads(path.read_bytes()))
    raise FileNotFoundError("Missing icons.json vector path catalog")


PATHS: dict[str, str] = _load_icon_paths()


def sky(code: int | None, day: bool) -> str:
    if code in (0, 1):
        return "sun" if day else "moon"
    if code == 2:
        return "cloud-sun" if day else "cloud-moon"
    if code == 3:
        return "cloud"
    if code in (45, 48):
        return "cloud-fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snowflake"
    if code in (95, 96, 99):
        return "cloud-lightning"
    if code in (51, 53, 55, 56, 57):
        return "cloud-drizzle"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "cloud-rain"
    return "cloud"


@lru_cache(maxsize=256)
def icon(
    name: str,
    color: str,
    weather: bool = False,
    dark: bool = True,
) -> QSvgRenderer:
    fill = "none"
    defs = ""
    if weather:
        if name == "sun":
            a, b = (t.GOLD, t.AMBER) if dark else ("#FBBF24", "#EA580C")
        else:
            a, b = (t.MIST, t.SKY) if dark else ("#60A5FA", "#0284C7")
        defs = (
            '<defs><linearGradient id="sky" x2="0" y2="1">'
            f'<stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/>'
            "</linearGradient></defs>"
        )
        fill = "url(#sky)"
        color = a
    opacity = ""
    if len(color)==9 and color.startswith("#"):
        opacity = f'stroke-opacity="{int(color[1:3],16)/255:.3f}" '
        color="#"+color[3:]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="{fill}" stroke="{color}" stroke-width="1.75" {opacity}'
        f'stroke-linejoin="round" stroke-linecap="round">{defs}{PATHS[name]}</svg>'
    )
    return QSvgRenderer(svg.encode("utf-8"))


def draw_ring(p: QPainter, box: QRectF, remaining: float, color: str) -> None:
    """Draw a clockwise countdown progress ring natively via QPainter without SVG allocations."""
    if remaining <= 0:
        return
    clamped = min(1.0, remaining)
    scale = box.width() / 32.0
    inset = 2.0 * scale
    arc_rect = box.adjusted(inset, inset, -inset, -inset)
    pen = QPen(
        QColor(color),
        3.0 * scale,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
    )
    p.save()
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(pen)
    if clamped >= 1.0:
        p.drawEllipse(arc_rect)
    else:
        span_16 = round(360.0 * 16.0 * clamped)
        p.drawArc(arc_rect, 90 * 16, span_16)
    p.restore()


def pose(age: float) -> tuple[float, float]:
    return 32.0 - 20.0 * math.exp(-9.0 * age), 26.0 * math.cos(15.0 * age) * math.exp(-4.0 * age)


def draw_device(
    p: QPainter,
    name: str,
    x: float,
    y: float,
    scale: float,
    age: float,
    dark: bool = True,
) -> None:
    height, angle = pose(age)
    p.save()
    p.translate(x, y + scale * (height - 32.0))
    p.scale(scale, scale)
    p.rotate(angle)

    def block(
        left: int, top: int, w: int, h: int, r: int, ink: str, outline: bool = False
    ) -> None:
        p.setPen(QPen(QColor("#334155"), 0.8) if outline and not dark else Qt.PenStyle.NoPen)
        p.setBrush(QColor(ink))
        p.drawRoundedRect(QRectF(left, top, w, h), r, r)

    kind = name.casefold()
    if "speaker" in kind:
        block(-15, -20, 30, 40, 8, t.SHELL if dark else "#CBD5E1", True)
        for cy in (-10, 6):
            block(-7, cy, 14, 14, 7, t.DRIVER)
    elif any(word in kind for word in ("airpod", "bud", "in-ear", "pods")):
        for cx in (-15, 3):
            block(cx, -13, 14, 18, 7, t.WHITE, True)
            block(cx + 7, 0, 6, 16, 3, t.STEM if dark else "#94A3B8")
            block(cx + 2, -9, 7, 5, 2, t.VENT)
    else:
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(t.BAND if dark else "#64748B"), 4))
        p.drawArc(QRectF(-17, -18, 34, 38), 0, 2880)
        for cx in (-19, 9):
            block(cx, -2, 11, 20, 5, t.PAD if dark else "#94A3B8")
    p.restore()


@lru_cache(maxsize=96)
def cached_font(size: int, bold: bool = True, mono: bool = False) -> QFont:
    font = QFont()
    font.setFamilies(list(t.MONO_FONTS if mono else t.FONTS))
    font.setPixelSize(size)
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    if size > 25 and not mono:
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, -0.7)
    return font


@lru_cache(maxsize=96)
def cached_metrics(size: int, bold: bool = True, mono: bool = False) -> QFontMetricsF:
    return QFontMetricsF(cached_font(size, bold, mono=mono))


@lru_cache(maxsize=1)
def english_locale() -> QLocale:
    return QLocale(QLocale.Language.English)
