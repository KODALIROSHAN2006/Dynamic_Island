"""Renderers for System Monitor and other Island panels."""

from __future__ import annotations

import time
from typing import Any

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPen, QTextOption

from ...core import theme as t
from ...core.strings import LABELS as S
from ...services.ai_search import parse_answer_blocks
from ...services.resources_monitor import gauge_color
from ..primitives import Surface


def render_extras_screen(c: Surface, view: str) -> None:
    u = c.u
    pal = c.pal
    coord = u.coordinator
    cfg = u.cfg
    accent = t.resolve_accent(cfg.accent, dark=pal.is_dark)

    if view == "Resources":
        c.heading(S["Resources"])
        if cfg.mode == "Game":
            c.text(S["ResourcesPaused"], 18, 92, c.w - 36, 48, 13, pal.amber, "center", fit=True)
            return
        stats = coord.system_stats
        c.card(16, 48, 162, 104, r=16)
        c.card(188, 48, 162, 104, r=16)
        gauges = [
            (
                S["Cpu"],
                stats.cpu_percent,
                f"{stats.cpu_cores} cores" if stats.cpu_cores else S["ResourcesEmpty"],
                97.0,
            ),
            (
                S["Ram"],
                stats.ram_percent,
                f"{stats.ram_used_gb:.1f} / {stats.ram_total_gb:.0f} GB"
                if stats.ram_total_gb
                else S["ResourcesEmpty"],
                269.0,
            ),
        ]
        for label, pct, sub, cx in gauges:
            cy = 92.0
            rad = 28.0
            rect = QRectF(cx - rad, cy - rad, rad * 2, rad * 2)
            col = gauge_color(pct, pal.accent)
            track_col = QColor(col)
            track_col.setAlphaF(0.24 if pal.is_dark else 0.18)
            p = c.p
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(track_col, 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawEllipse(rect)
            share = max(0.0, min(1.0, pct / 100.0))
            if share > 0.005:
                p.setPen(QPen(QColor(col), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(rect, 90 * 16, round(-share * 360 * 16))
            c.text(f"{pct:.0f}%", cx - 28, cy - 15, 56, 20, 15, pal.text)
            c.text(label, cx - 26, cy + 4, 52, 16, 10, pal.second)
            c.text(sub, cx - 70, cy + 34, 140, 18, 11, pal.tertiary, bold=False, fit=True)

        # Dual rolling sparkline strip
        c.card(16, 158, c.w - 32, 52, r=14)
        cpu_col = gauge_color(stats.cpu_percent, pal.accent)
        ram_col = gauge_color(stats.ram_percent, pal.ice)
        c.text("CPU load history", 26, 162, 140, 14, 10, pal.tertiary, "left")
        c.text(
            f"RAM {stats.ram_percent:.0f}%",
            c.w - 110,
            162,
            84,
            14,
            10,
            ram_col,
            "right",
        )
        hist = stats.history_cpu[-24:]
        if hist:
            bar_w = (c.w - 56) / 24.0
            for idx, sample in enumerate(hist):
                bh = max(3.0, (sample / 100.0) * 22.0)
                bx = 26 + idx * bar_w
                by = 202.0 - bh
                c.box(bx, by, max(3.0, bar_w - 3.0), bh, cpu_col, 1.5)
        return

    if view == "AiSearch":
        from ..primitives import BackButton

        BackButton(c)
        c.text(S["AiSearch"], 50, 8, max(90, c.w - 152), 32, 16, pal.text, "left", fit=True)
        messages = u.ai_messages
        has_messages = bool(messages)
        streaming_txt = u.ai_streaming_text
        showing_history = bool(
            u.ai_show_history
            or (not has_messages and not u.ai_loading and not u.ai_error and u.ai_history and not u.smart_matches)
        )
        hist_count = len(u.ai_history)
        hist_label = f"{S['History']} ({hist_count})" if hist_count else S["History"]
        c.button(
            "ai_history",
            c.w - 94,
            10,
            82,
            28,
            label=hist_label,
            color=t.contrast_ink(accent) if showing_history else pal.second,
            fill_color=accent if showing_history else pal.fill,
        )

        has_query = bool(u.search_input.text().strip())
        c.box(14, 48, c.w - 28, 38, pal.input_bg, r=19, border=pal.hairline)
        c.glyph("search", 30, 67, 15, pal.tertiary)
        if u.ai_loading:
            c.button(
                "ai_stop",
                c.w - 46,
                52,
                30,
                30,
                icon="square",
                color=t.contrast_ink(pal.danger),
                fill_color=pal.danger,
            )
        else:
            c.button(
                "ai_submit",
                c.w - 46,
                52,
                30,
                30,
                icon="arrow-up",
                color=t.contrast_ink(accent) if has_query else pal.tertiary,
                fill_color=accent if has_query else pal.fill,
            )

        empty = not (showing_history or has_messages or u.ai_loading or u.ai_error
                     or streaming_txt or u.smart_matches or u.ai_submitted_query)
        footer = 12 if empty else 52
        card_x, card_y, card_w, card_h = 14.0, 96.0, float(c.w - 28), float(c.h - 96 - footer)
        c.card(card_x, card_y, card_w, card_h, r=14)

        if showing_history:
            c.text(S["RecentSearches"], card_x + 12, card_y + 8, 160, 22, 11, pal.tertiary, "left")
            if hist_count:
                c.button(
                    "ai_clear_history",
                    card_x + card_w - 104,
                    card_y + 8,
                    92,
                    24,
                    label=S["ClearHistory"],
                    color=pal.danger,
                )
            if not u.ai_history:
                c.text(S["HistoryEmpty"], card_x + 16, card_y + card_h / 2 - 12, card_w - 32, 24, 13, pal.second)
            else:
                clip_area = QRectF(card_x + 8, card_y + 36, card_w - 16, card_h - 44)
                c.p.save()
                c.p.setClipRect(clip_area)
                row_h = 46.0
                total_h = hist_count * (row_h + 6.0)
                u.ai_max_scroll = max(0.0, total_h - clip_area.height())
                u.ai_scroll = max(0.0, min(u.ai_max_scroll, u.ai_scroll))
                for idx, entry in enumerate(u.ai_history):
                    ry = card_y + 38.0 + idx * (row_h + 6.0) - u.ai_scroll
                    if ry + row_h < clip_area.top() or ry > clip_area.bottom():
                        continue
                    hovered = c.hit(f"ai_hist:{idx}", card_x + 10, ry, card_w - 20, row_h)
                    c.box(
                        card_x + 10,
                        ry,
                        card_w - 20,
                        row_h,
                        pal.press if (hovered or entry.id == u.ai_active_thread_id) else pal.fill,
                        10,
                        border=pal.hairline,
                    )
                    c.text(entry.query, card_x + 20, ry + 5, card_w - 64, 18, 12, pal.text, "left", fit=True)
                    c.text(entry.preview, card_x + 20, ry + 23, card_w - 64, 16, 11, pal.tertiary, "left", bold=False, fit=True)
                    turns = max(1, (len(entry.messages) + 1) // 2)
                    c.text(f"{turns}t", card_x + card_w - 48, ry + 12, 30, 20, 11, pal.second, "right")
                c.p.restore()
        elif has_messages or u.ai_loading or u.ai_error:
            content_rect = QRectF(card_x + 10, card_y + 8, card_w - 20, card_h - 16)
            inner_w = content_rect.width()

            y_cursor = 0.0
            draw_ops: list[tuple[str, Any]] = []
            opt = QTextOption(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            wrap = Qt.TextFlag.TextWordWrap | Qt.TextFlag.TextWrapAnywhere

            def measure_assistant_blocks(raw_txt: str, top_offset: float) -> tuple[float, list[tuple[str, Any]]]:
                blocks = parse_answer_blocks(raw_txt)
                block_y = top_offset
                b_ops: list[tuple[str, Any]] = []
                bw = inner_w - 20.0
                for blk in blocks:
                    if blk.kind == "heading":
                        sz = 13 if blk.level <= 2 else 12
                        fnt = c.font(sz, bold=True)
                        bm = QFontMetricsF(fnt)
                        bb = bm.boundingRect(QRectF(0, 0, bw, 1000), wrap, blk.text)
                        b_ops.append(("text", (block_y, bb.height(), blk.text, fnt, pal.text)))
                        block_y += bb.height() + 6.0
                    elif blk.kind in ("bullet_list", "ordered_list"):
                        fnt = c.font(12, bold=False)
                        bm = QFontMetricsF(fnt)
                        for item_idx, item_txt in enumerate(blk.items):
                            prefix = "• " if blk.kind == "bullet_list" else f"{item_idx + 1}. "
                            line = prefix + item_txt
                            bb = bm.boundingRect(QRectF(0, 0, bw - 8.0, 2000), wrap, line)
                            b_ops.append(("list_item", (block_y, bb.height(), line, fnt, pal.text)))
                            block_y += bb.height() + 4.0
                        block_y += 2.0
                    elif blk.kind == "code_block":
                        cfnt = c.font(11, bold=False, mono=True)
                        cm = QFontMetricsF(cfnt)
                        cb = cm.boundingRect(QRectF(0, 0, bw - 16.0, 4000), wrap, blk.code)
                        ch = cb.height() + 26.0
                        b_ops.append(("code", (block_y, ch, blk.language or "code", blk.code, cfnt)))
                        block_y += ch + 6.0
                    else:
                        fnt = c.font(12, bold=False)
                        bm = QFontMetricsF(fnt)
                        bb = bm.boundingRect(QRectF(0, 0, bw, 4000), wrap, blk.text)
                        b_ops.append(("text", (block_y, bb.height(), blk.text, fnt, pal.text)))
                        block_y += bb.height() + 6.0
                return block_y, b_ops

            for turn in messages:
                if turn.role == "user":
                    ufont = c.font(12, bold=True)
                    um = QFontMetricsF(ufont)
                    # Measure at the same width used for painting, including both 11px insets.
                    bw = min(inner_w * 0.88, max(72.0, um.horizontalAdvance(turn.content) + 25.0))
                    ubounds = um.boundingRect(QRectF(0, 0, bw - 22, 4000), wrap, turn.content)
                    bh = ubounds.height() + 16.0
                    draw_ops.append(("user", (y_cursor, bw, bh, turn.content, ufont)))
                    y_cursor += bh + 8.0
                else:
                    start_y = y_cursor
                    head = 28.0 if turn.model else 8.0
                    end_y, block_ops = measure_assistant_blocks(turn.content, start_y + head)
                    card_total_h = max(32.0, (end_y - start_y) + 4.0)
                    draw_ops.append(("assistant", (start_y, card_total_h, block_ops, False, turn.model)))
                    y_cursor += card_total_h + 8.0

            if u.ai_loading and streaming_txt:
                start_y = y_cursor
                end_y, block_ops = measure_assistant_blocks(streaming_txt, start_y + 30.0)
                card_total_h = max(56.0, (end_y - start_y) + 4.0)
                draw_ops.append(("assistant", (start_y, card_total_h, block_ops, True, "")))
                y_cursor += card_total_h + 8.0
            elif u.ai_loading:
                draw_ops.append(("loading", (y_cursor, 44.0)))
                y_cursor += 52.0
            elif u.ai_error:
                efont = c.font(12, bold=False)
                em = QFontMetricsF(efont)
                eb = em.boundingRect(QRectF(0, 0, inner_w - 20.0, 1000), Qt.TextFlag.TextWordWrap, u.ai_error)
                eh = eb.height() + 46.0
                draw_ops.append(("error", (y_cursor, eh, u.ai_error, efont)))
                y_cursor += eh + 8.0

            u.ai_max_scroll = max(0.0, y_cursor - content_rect.height())
            if u.ai_auto_scroll_bottom:
                u.ai_scroll = u.ai_max_scroll
                u.ai_auto_scroll_bottom = False
            else:
                u.ai_scroll = max(0.0, min(u.ai_max_scroll, u.ai_scroll))

            c.p.save()
            c.p.setClipRect(content_rect)
            base_x = content_rect.left()
            base_y = content_rect.top() - u.ai_scroll
            user_bg = QColor(pal.surface_card_solid)
            user_ink = QColor(pal.text)
            code_bg = "rgba(0, 0, 0, 0.34)" if pal.is_dark else "rgba(15, 23, 42, 0.06)"

            for kind, payload in draw_ops:
                if kind == "user":
                    yc, bw, bh, txt, fnt = payload
                    ry = base_y + yc
                    rx = base_x + inner_w - bw
                    c.p.setBrush(user_bg)
                    c.p.setPen(Qt.PenStyle.NoPen)
                    c.p.drawRoundedRect(QRectF(rx, ry, bw, bh), 16, 16)
                    c.p.setFont(fnt)
                    c.p.setPen(user_ink)
                    c.p.drawText(QRectF(rx + 11, ry + 7, bw - 22, bh - 12), txt, opt)
                elif kind == "assistant":
                    yc, ch, block_ops, is_stream, reply_model = payload
                    ry = base_y + yc
                    c.box(base_x, ry, inner_w, ch, pal.surface_card_solid, 16, border=pal.hairline)
                    if reply_model:
                        c.text(f"Model: {reply_model}", base_x + 14, ry + 5, inner_w - 28, 18,
                               10, pal.tertiary, "left", mono=True, fit=True)
                    if is_stream:
                        active_model = getattr(u, "ai_status_model", "") or cfg.gemini_model
                        c.text(
                            f"{active_model} · {S['Streaming']}",
                            base_x + 10,
                            ry + 5,
                            inner_w - 80,
                            18,
                            10,
                            pal.tertiary,
                            "left",
                            mono=True,
                            fit=True,
                        )
                        c.button("ai_stop", base_x + inner_w - 64, ry + 4, 56, 22, label=S["StopGenerating"], color=pal.danger)
                    for bkind, bp in block_ops:
                        if bkind == "text":
                            by_off, bh, txt, fnt, col = bp
                            c.p.setFont(fnt)
                            c.p.setPen(QColor(col))
                            c.p.drawText(QRectF(base_x + 10, base_y + by_off, inner_w - 20, bh + 4), txt, opt)
                        elif bkind == "list_item":
                            by_off, bh, txt, fnt, col = bp
                            c.p.setFont(fnt)
                            c.p.setPen(QColor(col))
                            c.p.drawText(QRectF(base_x + 16, base_y + by_off, inner_w - 28, bh + 4), txt, opt)
                        elif bkind == "code":
                            by_off, ch_code, lang, code_txt, cfnt = bp
                            cy_box = base_y + by_off
                            c.box(base_x + 10, cy_box, inner_w - 20, ch_code, code_bg, 10, border=pal.hairline)
                            c.text((lang or "code").lower(), base_x + 18, cy_box + 2, 120, 16, 10, pal.tertiary, "left", bold=True, mono=True)
                            c.p.setFont(cfnt)
                            c.p.setPen(QColor(pal.text))
                            c.p.drawText(QRectF(base_x + 18, cy_box + 20, inner_w - 36, ch_code - 24), code_txt, opt)
                elif kind == "loading":
                    yc, lh = payload
                    ry = base_y + yc
                    c.box(base_x, ry, inner_w, lh, pal.surface_card_solid, 16, border=pal.hairline)
                    pulse = 0.55 + 0.45 * abs((time.monotonic() * 1.8) % 2.0 - 1.0)
                    c.p.save()
                    c.p.setOpacity(pulse)
                    c.glyph("sparkles", base_x + 18, ry + 22, 14, pal.second)
                    c.p.restore()
                    c.text(S["SearchLoading"], base_x + 32, ry + 11, 130, 22, 12, pal.second, "left")
                    for dot_i in range(3):
                        phase = (time.monotonic() * 4.0 - dot_i * 0.6) % 3.14
                        dy = -2.5 * abs(phase - 1.57) + 2.5
                        c.box(base_x + 104 + dot_i * 8, ry + 20 - dy, 4, 4, pal.second, 2)
                    c.button("ai_stop", base_x + inner_w - 64, ry + 9, 56, 26, label=S["StopGenerating"], color=pal.danger)
                elif kind == "error":
                    yc, eh, err_txt, efont = payload
                    ry = base_y + yc
                    c.box(base_x, ry, inner_w, eh, pal.surface_card_solid, 16, border=pal.danger)
                    c.p.setFont(efont)
                    c.p.setPen(QColor(pal.danger))
                    c.p.drawText(QRectF(base_x + 10, ry + 8, inner_w - 20, eh - 38), err_txt, opt)
                    c.button("ai_retry", base_x + 10, ry + eh - 32, 82, 24, label="Try again", color=t.contrast_ink(accent), fill_color=accent)
                    c.button("AiSettings", base_x + 98, ry + eh - 32, 92, 24, label="AI settings", color=pal.text)
                    c.button("ai_clear", base_x + 196, ry + eh - 32, 82, 24, label=S["NewSearch"], color=pal.second)
            c.p.restore()
        elif u.smart_matches:
            c.text("Smart Search Matches", card_x + 12, card_y + 8, 180, 20, 11, pal.tertiary, "left")
            for idx, match in enumerate(u.smart_matches[:4]):
                ry = card_y + 32 + idx * 42
                hovered = c.hit(f"smart_open:{idx}", card_x + 10, ry, card_w - 20, 36)
                c.box(card_x + 10, ry, card_w - 20, 36, pal.press if hovered else pal.fill, 10, border=pal.hairline)
                c.text(match.title, card_x + 20, ry + 3, card_w - 110, 16, 12, pal.text, "left", fit=True)
                c.text(match.subtitle, card_x + 20, ry + 19, card_w - 110, 14, 10, pal.second, "left", bold=False, fit=True)
                c.text(match.kind, card_x + card_w - 86, ry + 8, 66, 20, 10, pal.second, "right")
        else:
            c.glyph("sparkles", card_x + card_w / 2, card_y + card_h / 2 - 26, 20, pal.second)
            c.text(S["SearchEmptyTitle"], card_x + 16, card_y + card_h / 2 - 6, card_w - 32, 22, 13, pal.text)
            status_state = getattr(u, "ai_status_state", "offline")
            active_model = getattr(u, "ai_status_model", "") or "gemini-3.5-flash-lite"
            if u.ai_gemini_available:
                empty_hint = f"{S['SearchEmptyHint']} ({active_model})"
                hint_color = pal.tertiary
            elif status_state == "checking":
                empty_hint = S["AiConnecting"]
                hint_color = pal.second
            else:
                empty_hint = getattr(u, "ai_status_error", "") or S["AiOfflineHint"]
                hint_color = pal.amber
            c.text(
                empty_hint,
                card_x + 24,
                card_y + card_h / 2 + 18,
                card_w - 48,
                28,
                11,
                hint_color,
                bold=False,
                fit=True,
            )

        copied_active = time.monotonic() < u.ai_copied_until
        latest_ans = next((m.content for m in reversed(messages) if m.role == "assistant"), u.ai_answer)
        actions = []
        if latest_ans:
            actions.append(("ai_copy", S["AnswerCopied"] if copied_active else S["CopyAnswer"]))
        if has_messages or u.ai_submitted_query:
            if not u.ai_loading:
                actions.append(("ai_regenerate", S["Regenerate"]))
            actions.append(("ai_clear", S["NewSearch"]))
        for index, (key, label) in enumerate(actions):
            c.button(
                key, 14 + index * 118, c.h - 42, 110, 30,
                label=label, color=pal.text,
                fill_color=pal.press if key == "ai_copy" and copied_active else None,
            )
        return
