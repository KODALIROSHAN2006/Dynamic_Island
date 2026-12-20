"""Theme-aware drawing primitives, hit-target tracking, and Apple iOS-inspired reusable widgets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

from ..core import theme as t
from ..core.strings import LABELS as S
from . import resources as res

if TYPE_CHECKING:
    from .window import IslandWindow


@dataclass(frozen=True)
class Target:
    key: str
    rect: QRectF
    slider: bool = False


class Surface:
    """Immediate-mode theme-aware canvas collecting hit regions for pointer and keyboard navigation."""

    def __init__(
        self,
        window: IslandWindow,
        painter: QPainter,
        width: int,
        height: int,
    ) -> None:
        self.u = window
        self.p = painter
        self.w = width
        self.h = height
        self.pal: t.ThemePalette = window.colors
        self.pointer: QPointF = window.pointer
        self.focus_index: int = window.focus
        self.pressed_key: str = window.pressed
        self.hits: list[Target] = []

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        color: str | None = None,
        r: float = t.CONTROL_RADIUS,
        border: str | None = None,
    ) -> None:
        if w <= 0 or h <= 0:
            return
        self.p.setBrush(QColor(color if color is not None else self.pal.fill))
        self.p.setPen(QPen(QColor(border), 1.0) if border else Qt.PenStyle.NoPen)
        self.p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def divider(self, x: float, y: float, w: float) -> None:
        if w <= 0:
            return
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QColor(self.pal.hairline))
        self.p.drawRect(QRectF(x, y, w, 0.75))

    def card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        r: float = t.CARD_RADIUS,
    ) -> None:
        if min(w, h) <= 0:
            return
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(x, y, w, h), r, r)
        finish = QLinearGradient(x, y, x, y + max(1.0, min(h, 94.0)))
        finish.setColorAt(0, QColor("#202024" if self.pal.is_dark else "#FFFFFF"))
        finish.setColorAt(1, QColor(self.pal.surface_card))
        self.p.fillPath(shape, finish)
        self.p.strokePath(shape, QPen(QColor(self.pal.hairline), 0.75))

    def badge(
        self,
        x: float,
        y: float,
        size: float,
        glyph: str,
        key: str = "",
        active: bool = False,
        danger: bool = False,
    ) -> None:
        """Draw an iOS Settings-style rounded-square icon tile."""
        pal = self.pal
        bg = t.badge_color(key, dark=pal.is_dark) if key and not danger else None
        if danger:
            self.box(x, y, size, size, "#24FF453A", t.ICON_CAPSULE_RADIUS)
            self.glyph(glyph, x + size / 2, y + size / 2, size * 0.54, color=pal.danger)
        elif bg:
            shape = QPainterPath()
            shape.addRoundedRect(QRectF(x, y, size, size), t.ICON_CAPSULE_RADIUS, t.ICON_CAPSULE_RADIUS)
            color = QColor(bg)
            material = QLinearGradient(x, y, x + size * 0.35, y + size)
            material.setColorAt(0, color.lighter(113))
            material.setColorAt(1, color.darker(116))
            self.p.fillPath(shape, material)
            self.glyph(glyph, x + size / 2, y + size / 2, size * 0.54, color=t.WHITE)
        else:
            self.box(
                x,
                y,
                size,
                size,
                pal.press if active else pal.fill,
                t.ICON_CAPSULE_RADIUS,
            )
            self.glyph(
                glyph,
                x + size / 2,
                y + size / 2,
                size * 0.54,
                color=pal.text if active else pal.second,
            )

    def image(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        pic: QPixmap,
        r: float = 12,
    ) -> None:
        if pic.isNull():
            return
        rect = QRectF(x, y, w, h)
        path = QPainterPath()
        path.addRoundedRect(rect, r, r)
        self.p.save()
        self.p.setClipPath(path)
        side = min(pic.width(), pic.height())
        self.p.drawPixmap(
            rect,
            pic,
            QRectF((pic.width() - side) / 2, (pic.height() - side) / 2, side, side),
        )
        self.p.restore()

    def glyph(
        self,
        name: str,
        x: float,
        y: float,
        size: float = 18,
        color: str | None = None,
        weather: bool = False,
    ) -> None:
        if weather:
            art = res.weather_art(name)
            if not art.isNull():
                dest = QRectF(x - size / 2, y - size / 2, size, size)
                self.p.drawPixmap(dest, art, QRectF(art.rect()))
                return
        res.icon(
            name,
            color if color is not None else self.pal.text,
            weather,
            dark=self.pal.is_dark,
        ).render(self.p, QRectF(x - size / 2, y - size / 2, size, size))

    def font(self, size: int, bold: bool = True, mono: bool = False) -> QFont:
        return res.cached_font(size, bold, mono=mono)

    def text(
        self,
        label: str,
        x: float,
        y: float,
        w: float,
        h: float,
        size: int = 14,
        color: str | None = None,
        align: str = "center",
        bold: bool = True,
        fit: bool = False,
        mono: bool = False,
    ) -> None:
        ink_color = color if color is not None else self.pal.text
        metrics = res.cached_metrics(size, bold, mono=mono)
        while fit and size > 10 and metrics.horizontalAdvance(label) > w:
            size -= 1
            metrics = res.cached_metrics(size, bold, mono=mono)
        font = res.cached_font(size, bold, mono=mono)
        elided = metrics.elidedText(label, Qt.TextElideMode.ElideRight, w)
        self.p.setFont(font)
        self.p.setPen(QColor(ink_color))
        pos = {
            "left": Qt.AlignmentFlag.AlignLeft,
            "center": Qt.AlignmentFlag.AlignHCenter,
            "right": Qt.AlignmentFlag.AlignRight,
        }
        self.p.drawText(
            QRectF(x, y, w, h),
            pos[align] | Qt.AlignmentFlag.AlignVCenter,
            elided,
        )

    def hit(
        self, key: str, x: float, y: float, w: float, h: float, slider: bool = False
    ) -> bool:
        rect = QRectF(x, y, w, h)
        active = rect.contains(self.pointer) or self.focus_index == len(self.hits)
        self.hits.append(Target(key, rect, slider))
        return active

    def finish(self) -> list[Target]:
        if 0 <= self.focus_index < len(self.hits):
            rect = self.hits[self.focus_index].rect.adjusted(-3, -3, 3, 3)
            self.p.setPen(QPen(QColor(t.resolve_accent(self.u.cfg.accent, dark=self.pal.is_dark)), 2))
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            self.p.drawRoundedRect(rect, 12, 12)
        return self.hits

    def button(
        self,
        key: str,
        x: float,
        y: float,
        w: float,
        h: float,
        label: str = "",
        icon: str = "",
        color: str | None = None,
        fill_color: str | None = None,
    ) -> None:
        active = self.hit(key, x, y, w, h)
        bg = (
            fill_color
            if fill_color is not None
            else (self.pal.press if active or self.pressed_key == key else self.pal.fill)
        )
        self.box(
            x,
            y,
            w,
            h,
            bg,
            min(12.0, h / 2.0),
            border=self.pal.hairline if self.pal.is_dark is False else None,
        )
        ink = color if color is not None else self.pal.text
        if icon:
            self.glyph(icon, x + w / 2, y + h / 2, min(19.0, h - 6), color=ink)
        else:
            fixed_size = key in ("ai_copy", "ai_regenerate", "ai_clear")
            self.text(label or S[key], x + 6, y, w - 12, h, 13, ink, fit=not fixed_size)

    def segmented(
        self,
        prefix: str,
        x: float,
        y: float,
        w: float,
        h: float,
        options: tuple[str, ...],
        selected: str,
        accent: str | None = None,
    ) -> None:
        pal = self.pal
        self.box(x, y, w, h, pal.fill, r=min(11.0, h / 2.0), border=pal.hairline)
        pad = 3.0
        seg_w = (w - pad * 2) / max(1, len(options))
        active_bg = pal.surface_card_solid if accent is None else accent
        for idx, opt in enumerate(options):
            sx = x + pad + idx * seg_w
            sy = y + pad
            sh = h - pad * 2
            is_selected = opt == selected
            hovered = self.hit(f"{prefix}{opt}", sx, sy, seg_w, sh)
            if is_selected:
                self.box(sx, sy, seg_w, sh, active_bg, r=min(8.0, sh / 2.0))
                ink = t.contrast_ink(active_bg) if accent else pal.text
            else:
                if hovered:
                    self.box(sx, sy, seg_w, sh, pal.press, r=min(8.0, sh / 2.0))
                ink = pal.second
            self.text(opt, sx + 2, sy, seg_w - 4, sh, 12, ink, fit=True)

    def heading(self, label: str) -> None:
        BackButton(self)
        self.text(label, 52, 8, self.w - 104, 32, 17, self.pal.text, fit=True)


class BackButton:
    def __init__(self, c: Surface) -> None:
        active = c.hit("Back", 12, 8, 30, 30)
        c.box(
            12,
            8,
            30,
            30,
            c.pal.press if active else c.pal.fill,
            15,
            border=c.pal.hairline if not c.pal.is_dark else None,
        )
        c.glyph("chevron-left", 27, 23, 16, c.pal.text)


class Toggle:
    def __init__(self, c: Surface, x: int, y: int, on: bool) -> None:
        pal = c.pal
        c.box(x, y, 46, 26, pal.on if on else pal.track, 13)
        offset = c.u.toggle_value if c.hits and c.hits[-1].key=='dnd' else float(on)
        knob_x = x + 2 + 20 * offset
        c.box(knob_x, y + 3, 22, 22, pal.shade, 11)
        c.box(knob_x, y + 2, 22, 22, pal.thumb, 11)


class MenuRow:
    def __init__(
        self,
        c: Surface,
        key: str,
        index: int,
        label: str,
        glyph: str = "",
        value: str = "",
        chosen: bool = False,
        last: bool = False,
        *,
        top: int = 46,
    ) -> None:
        pal = c.pal
        y = top + index * 46
        active = c.hit(key, 10, y + 1, c.w - 20, 44)
        if active or chosen:
            c.box(
                10,
                y + 1,
                c.w - 20,
                42,
                pal.press if c.pressed_key == key else pal.fill,
                r=11,
            )
        danger = key in ("Quit","Collapse")
        ink = pal.danger if danger else pal.text
        if glyph:
            c.badge(
                20,
                y + 7,
                30,
                glyph,
                key=key,
                active=active,
                danger=danger,
            )
        start = 60 if glyph else 20
        offset = (
            0.0
            if not value
            else min(
                c.w / 2.0,
                res.cached_metrics(13).horizontalAdvance(value) + 6.0,
            )
        )
        c.text(
            label,
            start,
            y,
            c.w - start - offset - 46,
            44,
            14,
            ink,
            "left",
            fit=True,
        )
        if key == "dnd":
            Toggle(c, c.w - 64, y + 9, c.u.cfg.dnd)
        elif chosen:
            c.glyph("check", c.w - 30, y + 22, 16, color=t.resolve_accent(c.u.cfg.accent, dark=pal.is_dark))
        elif not danger and not key.startswith("choose:"):
            if key == "Shelf" and value and c.u.view != "Menu":
                c.text(value, c.w - 43, y, 26, 44, 14, pal.second)
            else:
                if value:
                    c.text(
                        value,
                        c.w - 44 - offset,
                        y,
                        offset,
                        44,
                        13,
                        pal.second,
                        "right",
                    )
                c.glyph("chevron-right", c.w - 28, y + 22, 15, pal.tertiary)
        if not last:
            c.divider(start, y + 45, c.w - start - 18)


class Slider:
    def __init__(
        self,
        c: Surface,
        key: str,
        x: float,
        y: float,
        w: float,
        fraction: float,
        accent_color: str | None = None,
    ) -> None:
        pal = c.pal
        active = c.hit(key, x, y - 13, w, 26, True)
        c.box(x, y - 2.5, w, 5, pal.track, 2.5)
        length = w * min(1.0, max(0.0, fraction))
        c.box(x, y - 2.5, length, 5, accent_color or pal.second, 2.5)
        r = 8 if active else 7
        c.box(x + length - r, y - r + 1, r * 2, r * 2, pal.shade, r)
        c.box(
            x + length - r,
            y - r,
            r * 2,
            r * 2,
            pal.thumb,
            r,
            border=pal.hairline if not pal.is_dark else None,
        )


class Picker:
    def __init__(
        self, c: Surface, title: str, values: tuple[str, ...], selected: str
    ) -> None:
        c.heading(title)
        c.card(8, 44, c.w - 16, len(values) * 46 + 4, r=16)
        last_idx = len(values) - 1
        for i, name in enumerate(values):
            MenuRow(c, f"choose:{i}", i, name, chosen=selected == name, last=(i == last_idx))
