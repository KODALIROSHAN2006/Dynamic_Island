"""Compact and expanded Apple Music-inspired player renderers with synchronized lyrics."""

from __future__ import annotations

import bisect
import math
import time

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPixmap

from ...core import theme as t
from .. import resources as res
from ..primitives import Slider, Surface
from .common import duration
from .player_stage import paint_player_stage


def artwork_accent(pixmap: QPixmap, dark: bool) -> str:
    """Sample the cover once per track and constrain the color for readable controls."""
    if pixmap.isNull():
        return ""
    from PySide6.QtGui import QColor
    image = pixmap.toImage().scaled(12, 12)
    colors = [image.pixelColor(x, y) for x in range(12) for y in range(12)]
    vivid = [c for c in colors if c.alpha() > 180 and c.saturation() > 45 and c.value() > 50]
    if not vivid:
        return ""
    from collections import Counter
    bucket = Counter(c.hue() // 20 for c in vivid).most_common(1)[0][0]
    return QColor.fromHsv(bucket * 20 + 10, 150 if dark else 220, 250 if dark else 145).name()



def render_player(c: Surface, compact: bool) -> None:
    u = c.u
    pal = c.pal
    coord = u.coordinator
    m = coord.media
    cfg = u.cfg
    accent = t.resolve_accent(cfg.accent, dark=pal.is_dark)
    if cfg.accent == "Album Art":
        if pal.is_dark not in u.art_colors:
            u.art_colors[pal.is_dark] = artwork_accent(u.cover, pal.is_dark)
        accent = u.art_colors[pal.is_dark] or u.skin.get("accent", accent)
    now = time.monotonic()
    position = coord.clock.read(now)
    length = m.length or 1.0
    elapsed = position - (coord.bt_lyric_delay if coord.headset else 0.0)
    index = bisect.bisect_right(coord.lines, elapsed, key=lambda line: line[0]) - 1
    title = m.title

    if compact:
        bar_width = max(0, len(coord.bands) * 6 - 2) if cfg.mode != "Game" else 0
        equalizer_x = c.w - 12 - bar_width
        timer_x = equalizer_x - 83
        if u.timer.total:
            c.button(
                "TimerBig",
                timer_x,
                4,
                73,
                30,
                duration(u.timer.left()),
                color=pal.amber,
            )
        c.image(7, 5, 28, 28, u.cover, r=8)
        c.text(
            coord.lines[index][1] if index >= 0 else title,
            40,
            4,
            max(1, (timer_x if u.timer.total else equalizer_x) - 48),
            30,
            13,
            pal.text,
            align="left",
            fit=True,
        )
    else:
        if cfg.mode != "Game":
            phase = position if u.motion and cfg.mode != "Economy" else 0.0
            paint_player_stage(c, cfg.background, pal.accent, phase)
        header = "#76101317"
        c.box(9, 9, c.w - 18, 91, header, 18, border=pal.hairline)
        c.image(19, 17, 74, 74, u.cover, r=12)
        c.hit("Open", 19, 17, 74, 74)
        c.text(title, 105, 21, 214, 30, 19, pal.text, align="left")
        c.text(m.artist, 105, 52, 214, 24, 14, pal.second, "left")

        for j in range(3):
            line = index - 1 + j
            if not 0 <= line < len(coord.lines):
                continue
            start, text = coord.lines[line]
            y = 106 + j * 22
            age = max(0.0, elapsed - start)
            offset = 0.0
            if j == 1 and u.motion and cfg.mode != "Economy":
                if cfg.transition == "Smooth":
                    c.p.setOpacity(min(1.0, age * 5.0))
                else:
                    offset = (
                        (9.0 if cfg.transition == "Wave" else 14.0)
                        * math.exp(-age * 9.0)
                        * math.cos(age * 12.0)
                    )
            c.text(
                text,
                20,
                y + offset,
                358,
                22,
                16 if j == 1 else 13,
                pal.second,
                "left",
            )
            if j == 1:
                end = coord.lines[line + 1][0] if line + 1 < len(coord.lines) else length
                c.p.save()
                c.p.setClipRect(
                    QRectF(
                        20,
                        y - 2,
                        min(358.0, res.cached_metrics(16).horizontalAdvance(text))
                        * min(1.0, age / max(0.1, end - start)),
                        35,
                    )
                )
                c.text(text, 20, y + offset, 358, 22, 16, pal.text, "left")
                c.p.restore()
            c.p.setOpacity(1.0)

        c.text(duration(position), 14, 176, 46, 26, 12, pal.second)
        c.text(duration(length), 339, 176, 46, 26, 12, pal.second)
        Slider(c, "Seek", 65, 189, 268, position / length, accent_color=accent)
        if QRectF(65, 176, 268, 26).contains(u.pointer):
            x = u.pointer.x()
            height = {"Lift": 8, "Magnifier": 11, "Wave": 7}.get(
                cfg.seek_hover, 8
            )
            c.box(x - 26, 152, 52, 25, pal.surface_card_solid, 9, border=pal.hairline)
            c.text(duration((x - 65) / 268 * length), x - 26, 152, 52, 25, 12, pal.text)
            c.box(x - height, 189 - height, height * 2, height * 2, pal.thumb, height)

        c.button(
            "AppMute",
            16,
            210,
            36,
            38,
            icon="volume-x" if coord.player_audio.mute else "volume-2",
            color=pal.danger if coord.player_audio.mute else pal.text,
        )
        Slider(
            c,
            "AppVolume",
            65,
            229,
            91,
            coord.player_audio.level / 100.0,
        )
        for i, (key, glyph) in enumerate(
            [
                ("Previous", "skip-back"),
                ("Toggle", "pause" if m.playing else "play"),
                ("Next", "skip-forward"),
            ]
        ):
            c.button(key, 197 + i * 61, 208, 54, 42, icon=glyph, color=pal.text)

    if cfg.mode == "Game":
        return
    for i, v in enumerate(coord.bands):
        val = 0.35 if (cfg.mode == "Economy" and m.playing) else v
        bar_height = 4.0 if cfg.bars == "Dots" else max(4.0, 24.0 * val)
        c.box(
            (equalizer_x if compact else 333) + i * 6,
            (19 if compact else 47) - bar_height / 2.0,
            4,
            bar_height,
            pal.second,
            2,
        )
