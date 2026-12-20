"""Combined clipboard history and saved-file panel."""
from __future__ import annotations

from textwrap import wrap

from PySide6.QtGui import QPixmap

from ...core import theme as t
from ..primitives import Surface


def render_shelf(c: Surface) -> None:
    u = c.u
    pal = c.pal
    c.heading("Clipboard History")
    c.button("clipboard_close", c.w - 42, 9, 30, 30, icon="x", color=pal.second)
    if not u.cfg.clipboard_consent:
        accent = t.resolve_accent(u.cfg.accent, dark=pal.is_dark)
        c.card(12, 53, c.w - 24, 134, r=16)
        c.text("Save copied text, files and images", 22, 62, c.w - 44, 30, 14, pal.text)
        c.text("Copies stay on this device.", 22, 95, c.w - 44, 22, 11, pal.second)
        c.button("clipboard_consent", 28, 134, c.w - 56, 32, label="Enable all capture",
                 color=t.contrast_ink(accent), fill_color=accent)
        return

    items = u.history.items
    if not items:
        c.card(12, 53, c.w - 24, 98, r=16)
        c.glyph("clipboard-list", c.w / 2, 84, 25, pal.second)
        c.text("Copy something to begin", 20, 108, c.w - 40, 27, 13, pal.second)
        return
    accent = t.resolve_accent(u.cfg.accent, dark=pal.is_dark)
    c.button("clipboard_clear", c.w - 106, c.h - 36, 94, 27, label="Clear all", color=pal.danger)
    gap = 8
    tile_w = (c.w - 24 - gap * 4) / 5
    for j, item in enumerate(items[:20]):
        x = 12 + (j % 5) * (tile_w + gap)
        y = 52 + (j // 5) * 77
        active = c.hit("history_copy:" + item.uid, x, y, tile_w, 70)
        c.box(x, y, tile_w, 70, pal.press if active else pal.surface_card, 10)
        thumb = QPixmap(str(u.history.preview(item))) if item.pixels else QPixmap()
        label = " ".join(item.text.split()) if item.text else item.name
        if not thumb.isNull():
            c.image(x + 5, y + 17, tile_w - 10, 47, thumb, r=6)
        else:
            lines = wrap(label, width=13, max_lines=2, placeholder="…")
            for i, line in enumerate(lines):
                c.text(line, x + 5, y + (24 if len(lines) > 1 else 31) + i * 15,
                       tile_w - 10, 15, 12, pal.text, fit=True)
        c.button("history_pin:" + item.uid, x + 2, y + 1, 20, 18,
                 icon="pin", color=accent if item.pinned else pal.second)
        c.button("history_del:" + item.uid, x + tile_w - 22, y + 1, 20, 18, icon="x", color=pal.second)
