"""Menu, Settings, Look (with Auto/Light/Dark Theme Switch), Picker, Place, QR, and Update screen renderers."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..window import IslandWindow

from ... import __version__
from ...core import theme as t
from ...core.strings import LABELS as S
from ...core.strings import OPTIONS, menu_entries
from ..primitives import MenuRow, Picker, Slider, Surface, Toggle
from .common import (
    MENU_CARD_MARGIN,
    MENU_CARD_PADDING,
    MENU_CARD_ROW_HEIGHT,
    MENU_CARD_TOP,
)

SETTINGS_ROW_LIMIT = 8
SETTINGS_ROW_HEIGHT = 42
SETTINGS_CARD_TOP = 44
SETTINGS_CARD_PADDING = 4
SETTINGS_BOTTOM_PADDING = 8
SETTINGS_SCROLL_FOOTER = 32


def settings_label(u: IslandWindow, key: str) -> str:
    if key == "mode_monitor":
        return S["Monitor"]
    if key == "AiSettings" and u.ai_provider.name == "Ollama":
        return "AI Provider (Ollama)"
    return S[key]


def settings_rows(u: IslandWindow) -> list[tuple[str, str, str, bool | None]]:
    cfg = u.cfg
    rows: list[tuple[str, str, str, bool | None]] = [
        ("dnd", "moon", "", cfg.dnd),
        ("fullscreen_hide", "maximize-2", "", cfg.fullscreen_hide),
        ("AiSettings", "sparkles", "Gemini" if u.ai_provider.name == "gemini" else u.ai_provider.name, None),
        ("Transition", "music", cfg.transition, None),
        ("autostart", "monitor", "", u.autostart_active),
        ("Update", "download", __version__, None),
        ("Quit","log-out","",None),
    ]
    if u.has_multiple_displays():
        monitor = (S["Primary"] if not cfg.monitor else S["ActiveWindow"] if cfg.monitor == "active"
                   else cfg.monitor.replace(r"\\.\DISPLAY", "Display "))
        rows.append(("mode_monitor", "monitor", monitor, None))

    return sorted(rows, key=lambda row: (row[0] == "Quit", settings_label(u, row[0]).casefold()))


def settings_height(row_count: int) -> int:
    return (
        SETTINGS_CARD_TOP + min(row_count, SETTINGS_ROW_LIMIT) * SETTINGS_ROW_HEIGHT
        + SETTINGS_CARD_PADDING + SETTINGS_BOTTOM_PADDING
        + (SETTINGS_SCROLL_FOOTER if row_count > SETTINGS_ROW_LIMIT else 0)
    )


def render_settings_screen(c: Surface, view: str) -> None:
    u = c.u
    pal = c.pal
    cfg = u.cfg
    coord = u.coordinator
    accent = t.resolve_accent(cfg.accent, dark=pal.is_dark)

    if view == "Menu":
        c.text("Dynamic Island", 16, 1, c.w - 32, 30, 18, pal.text, align="center")
        entries = list(menu_entries())
        c.card(MENU_CARD_MARGIN, MENU_CARD_TOP, c.w - 2 * MENU_CARD_MARGIN,
               len(entries) * MENU_CARD_ROW_HEIGHT + MENU_CARD_PADDING, r=16)
        last_idx = len(entries) - 1
        for index, (key, (label, glyph)) in enumerate(entries):
            value = ""
            if key == "StudyHub":
                open_todos = sum(1 for item in u.study.todos if not item.completed)
                value = f"{open_todos} open" if open_todos else ""
            elif key == "Resources":
                value = (
                    S["ModeGame"]
                    if cfg.mode == "Game"
                    else f"{round(coord.system_stats.cpu_percent)}%"
                )
            MenuRow(c, key, index, label, glyph, value, last=(index == last_idx), top=MENU_CARD_TOP + 2)
    elif view=="AiSettings":
        c.heading("AI Provider")
        c.card(10,46,c.w-20,112,r=14)
        c.text(u.ai_status_model or u.ai_provider.name,18,52,c.w-36,26,14,pal.text,fit=True)
        c.text(u.ai_status_error or u.ai_status_state.title(),18,78,c.w-36,28,12,pal.second,fit=True)
        if u.ai_provider.name == "OpenRouter":
            chosen = "Auto (free)" if cfg.openrouter_model == "openrouter/free" else cfg.openrouter_model
            c.button("OpenRouterModels",18,111,c.w-36,36,label=f"Model: {chosen}")
        elif u.ai_provider.name == "Ollama":
            c.text("Local model",20,108,c.w-40,42,13,pal.second)
        else:
            label = "Web search is automatic" if u.ai_web_supported else "Web search unavailable"
            c.text(label,20,108,c.w-40,42,13,pal.second)
        c.button("AIGeminiKey",12,166,165,36,label="Set Gemini key")
        c.button("AIRefresh",184,166,165,36,label="Check connection")
        c.button("AIOpenRouterKey",12,211,165,36,label="OpenRouter key")
        c.button("AiSearch",184,211,165,36,label="Open assistant")
    elif view == "Settings":
        c.heading(S[view])
        rows = settings_rows(u)
        limit = SETTINGS_ROW_LIMIT
        u.settings_max_offset = max(0, len(rows) - limit)
        offset = min(u.settings_offset, u.settings_max_offset)
        rows = rows[offset:offset + limit]
        card_height = len(rows) * SETTINGS_ROW_HEIGHT + SETTINGS_CARD_PADDING
        c.card(10, SETTINGS_CARD_TOP, c.w - 20, card_height, r=16)
        footer_y = SETTINGS_CARD_TOP + card_height + 5
        if u.settings_max_offset:
            if offset:
                c.button("SettingsScrollUp", 12, footer_y, 72, 26, label="Up")
            if offset < u.settings_max_offset:
                c.button("SettingsScrollDown", c.w - 84, footer_y, 72, 26, label="Down")
            c.text(f"{offset + 1}–{offset + len(rows)}", 100, footer_y, c.w - 200, 26, 11, pal.second)
        last_idx = len(rows) - 1
        for i, (key, glyph, value, toggle_state) in enumerate(rows):
            y = SETTINGS_CARD_TOP + 2 + i * SETTINGS_ROW_HEIGHT
            active = c.hit(key, 12, y + 1, c.w - 24, 40)
            if active:
                c.box(
                    12,
                    y + 1,
                    c.w - 24,
                    40,
                    pal.press if c.pressed_key == key else pal.fill,
                    10,
                )
            c.badge(20, y + 6, 30, glyph, key=key, active=active, danger=key == "Quit")
            label = settings_label(u, key)
            c.text(label,60,y,c.w-146,40,14,pal.danger if key=="Quit" else pal.text,"left",fit=True)
            if toggle_state is not None:
                Toggle(c, c.w - 64, y + 7, toggle_state)
            else:
                if value:
                    c.text(value,c.w-134,y,110 if key=="Transition" else 92,40,13,pal.second,"right",fit=True)
                if key not in ("Transition","Quit"):
                    c.glyph("chevron-right", c.w - 28, y + 20, 15, pal.tertiary)
            if i < last_idx:
                c.divider(60, y + 41, c.w - 76)
    elif view == "Look":
        c.heading(S[view])

        # Apple-style segmented theme switcher: Auto · Light · Dark
        c.card(10,44,c.w-20,42,r=14)
        c.text(S["theme_mode"], 22, 48, 92, 34, 14, pal.text, align="left")
        c.segmented(
            "theme:",
            118,
            48,
            c.w - 134,
            34,
            OPTIONS["theme_mode"],
            cfg.theme_mode,
            accent=accent,
        )

        c.card(10, 88, c.w - 20, 82, r=14)
        for i, (key, lo, hi, unit) in enumerate(
            [("scale", 85, 130, "%"), ("gap", 0, 24, " px")]
        ):
            y = 108 + 42 * i
            n = getattr(cfg, key)
            c.text(S[key], 22, y - 21, 113, 42, 14, pal.text, align="left")
            Slider(c, key, 143, y, 136, (n - lo) / (hi - lo))
            c.text(str(n) + unit, 292, y - 20, 53, 40, 13, pal.second, "right")
            if i == 0:
                c.divider(22, 128, c.w - 44)

        pick_y_base = 178
        c.card(10, pick_y_base - 2, c.w - 20, 132, r=14)
        for n, code in enumerate(("bars", "progress", "background")):
            py = pick_y_base + n * 44
            active = c.hit("pick:" + code, 12, py + 1, c.w - 24, 40)
            if active:
                c.box(12, py + 1, c.w - 24, 40, pal.press, 10)
            c.text(S[code], 22, py, 165, 42, 14, pal.text, "left", fit=True)
            c.text(u.choice(code), c.w - 180, py, 158, 42, 13, pal.second, "right", fit=True)
            if n < 2:
                c.divider(22, py + 43, c.w - 44)

        c.card(10, 314, c.w - 20, 64, r=14)
        c.text(S["accent"], 22, 316, 150, 20, 13, pal.second, "left")
        c.text(cfg.accent, c.w - 150, 316, 128, 20, 12, pal.tertiary, "right")
        for idx, (swatch_name, _) in enumerate(t.ACCENTS):
            sx = 18 + idx * 33
            sy = 342
            c.hit(f"accent:{swatch_name}", sx, sy, 26, 26)
            fill = t.resolve_accent(swatch_name, dark=pal.is_dark)
            if cfg.accent == swatch_name:
                c.box(sx - 2, sy - 2, 30, 30, fill, 15)
                c.box(sx + 0.5, sy + 0.5, 25, 25, pal.surface_pill, 12.5)
            c.box(sx + 2, sy + 2, 22, 22, fill, 11, border=pal.hairline)
    elif view == "Picker":
        Picker(
            c,
            S["Transition" if u.picker == "transition" else u.picker],
            OPTIONS[u.picker],
            u.choice(u.picker),
        )
    elif view == "Place":
        c.heading(S["Place"])
        if coord.results:
            results = coord.results[:5]
            c.card(8, 90, c.w - 16, len(results) * 46 + 4, r=16)
            for idx, place in enumerate(results):
                MenuRow(
                    c,
                    "city:" + str(idx),
                    idx + 1,
                    place.name,
                    value=place.region,
                    last=(idx == len(results) - 1),
                )
        else:
            c.text(
                "Searching…" if u.city_delay.isActive() or coord.searching_city else
                S["NoMatch"] if u.input.text().strip() else S["Search"],
                16,
                120,
                322,
                36,
                14,
                pal.second,
            )
        c.button("Automatic", 14, 326, 155, 34, color=pal.text)
        c.button("Location", 178, 326, 162, 34, color=t.contrast_ink(accent), fill_color=accent)
    elif view == "Qr":
        c.heading(S[view])
        c.card(8, 44, c.w - 16, 96, r=16)
        for index, key in enumerate(("Screen", "Region")):
            MenuRow(c, key, index, S[key], "scan-line", last=(index == 1))
    elif view == "Update":
        c.heading(S[view])
        state = coord.update
        action = "Upgrade" if "asset" in state else "Try"
        text = (
            S["Latest"]
            if state.get("current")
            else S["Failed"]
            if state.get("error")
            else S["Available"]
            if state
            else S["Check"]
        )
        c.card(14, 48, c.w - 28, 86, r=16)
        c.text(text, 24, 54, c.w - 48, 26, 16, pal.text)
        c.text(state.get("tag_name", __version__), 24, 80, c.w - 48, 22, 13, pal.second)
        c.text(
            state.get("notes", "").splitlines()[0] if state.get("notes") else "",
            24,
            104,
            c.w - 48,
            24,
            12,
            pal.tertiary,
        )
        if coord.progress >= 0:
            c.text(f"{S['Download']} {coord.progress}%", 15, 146, c.w - 30, 38, 14, pal.text)
        elif state:
            c.button(action, 55, 146, c.w - 110, 40, color=t.contrast_ink(accent), fill_color=accent)
