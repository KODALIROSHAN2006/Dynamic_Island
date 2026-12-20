"""Study Hub and notification panels."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..window import IslandWindow

from collections.abc import Sequence
from datetime import datetime, timedelta

from ...core import theme as t
from ...core.strings import LABELS as S
from ...core.study import (
    STUDY_TABS,
    CalendarEvent,
    ExamItem,
    QuickNote,
    ReminderItem,
    StudyWorkspace,
    TimetableEntry,
    TodoItem,
)
from ..primitives import Surface

ROW_LIMIT = 4
ROW_HEIGHT = 42
CALENDAR_TABS = (("agenda", "All"), ("calendar", "Events"), ("timetable", "Classes"), ("exams", "Exams"))
CALENDAR_SECTIONS = frozenset(key for key, _ in CALENDAR_TABS)


StudyItem = TodoItem | CalendarEvent | ExamItem | TimetableEntry | QuickNote | ReminderItem
AgendaRow = tuple[str, CalendarEvent | ExamItem | TimetableEntry, datetime]


def _calendar_agenda(workspace: StudyWorkspace, now: datetime) -> list[AgendaRow]:
    days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

    def timestamp(value: str) -> datetime:
        try:
            date = datetime.fromisoformat(value)
            return date.astimezone().replace(tzinfo=None) if date.tzinfo else date
        except ValueError:
            return datetime.max

    def class_time(item: TimetableEntry) -> datetime:
        try:
            weekday = days.index(item.day[:3].title())
            hour, minute = map(int, item.start_time.split(":"))
            current = (now + timedelta(days=(weekday - now.weekday()) % 7)).replace(
                hour=hour, minute=minute, second=0, microsecond=0
            )
            return current if current >= now else current + timedelta(days=7)
        except ValueError:
            return datetime.max

    entries: list[AgendaRow] = [
        *(("calendar", item, timestamp(item.start_iso)) for item in workspace.events),
        *(("exams", item, timestamp(item.exam_date)) for item in workspace.exams),
        *(("timetable", item, class_time(item)) for item in workspace.timetable),
    ]
    entries.sort(key=lambda row: (row[2] < now.replace(hour=0, minute=0, second=0, microsecond=0), row[2]))
    return entries
TOOLS = {
    "todo": ("To Do", "Add task", "study_add_todo", "No tasks yet", "Add the first thing you want to get done.", "clipboard-list"),
    "timetable": ("Weekly classes", "Add class", "study_add_class", "No classes yet", "Add a class to build your timetable.", "graduation-cap"),
    "notes": ("Notes", "Add note", "study_add_note", "No notes yet", "Save something you want to remember.", "clipboard-list"),
    "exams": ("Exams", "Add exam", "study_add_exams", "No upcoming exams", "Add an exam to see its countdown.", "graduation-cap"),
    "reminders": ("Reminders", "Add reminder", "study_add_reminders", "No reminders", "Add a reminder and choose a time.", "bell"),
    "agenda": ("Calendar", "Add event", "study_add_calendar", "Nothing scheduled", "Add an event, class or exam.", "calendar"),
    "calendar": ("Events", "Add event", "study_add_calendar", "No events yet", "Add an event or import an .ics file.", "calendar"),
}


def rows_for(u: IslandWindow, tab: str) -> Sequence[StudyItem | AgendaRow]:
    if tab == "agenda":
        return _calendar_agenda(u.study, datetime.now())
    groups: dict[str, Sequence[StudyItem]] = {
        "todo": u.study.todos, "calendar": u.study.events, "exams": u.study.exams,
        "timetable": u.study.timetable, "notes": u.study.notes, "reminders": u.study.reminders,
    }
    if tab == "todo" and u.study_todo_filter != "all":
        done = u.study_todo_filter == "done"
        return [item for item in u.study.todos if item.completed == done]
    return groups.get(tab, ())


def rows_top(u: IslandWindow) -> int:
    if u.study_tab == "todo":
        return 166
    if u.study_tab in CALENDAR_SECTIONS:
        return 168 if u.study_calendar_feedback and u.study_tab in ("calendar", "agenda") else 147
    return 127


def panel_height(u: IslandWindow) -> int:
    tab = u.study_tab
    count = len(rows_for(u, tab))
    top = rows_top(u)
    return top + (min(count, ROW_LIMIT) * ROW_HEIGHT + 4 if count else 84) + (36 if count > ROW_LIMIT else 10)


def _date(value: str) -> str:
    try:
        stamp = datetime.fromisoformat(value)
        date = f"{stamp:%b} {stamp.day}"
        return f"{date} at {stamp:%H:%M}" if "T" in value or " " in value else date
    except ValueError:
        return value


def render_study_screen(c: Surface, view: str) -> None:
    u, pal = c.u, c.pal
    cfg, ws = u.cfg, u.study
    accent = t.resolve_accent(cfg.accent, dark=pal.is_dark)
    ink = t.contrast_ink(accent)

    if view == "StudyHub":
        c.heading(S["StudyHub"])
        c.card(14, 45, c.w - 28, 32, r=12)
        tab_w = (c.w - 38) / len(STUDY_TABS)
        labels = {"todo": "To Do", "reminders": "Reminders"}
        for i, (key, label) in enumerate(STUDY_TABS):
            active = u.study_tab in CALENDAR_SECTIONS if key == "calendar" else u.study_tab == key
            c.button(
                f"study_tab:{'agenda' if key == 'calendar' else key}", 19 + i * tab_w, 49, tab_w, 24,
                label=labels.get(key, label), color=accent if active else pal.second,
                fill_color=pal.surface_card_solid if active else None,
            )
        tab = u.study_tab
        width = c.w - 28
        title, add, action, empty_title, empty_text, glyph = TOOLS[tab]
        c.text(title, 17, 85, c.w - 155, 30, 18, pal.text, "left", fit=True)
        c.button(action, c.w - 146, 87, 132, 28, label=f"+ {add}", color=ink, fill_color=accent)
        if tab in CALENDAR_SECTIONS:
            filter_w = (c.w - 28) / len(CALENDAR_TABS)
            for i, (key, label) in enumerate(CALENDAR_TABS):
                active = key == tab
                c.button(f"study_tab:{key}", 14 + filter_w * i, 117, filter_w - 4, 23,
                         label=label, color=accent if active else pal.second,
                         fill_color=pal.fill if active else None)
            if tab in ("calendar", "agenda"):
                c.button("study_import_ics", c.w - 236, 87, 83, 28, label="Import .ics", color=pal.text)
                if u.study_calendar_feedback:
                    c.text(u.study_calendar_feedback, 17, 143, c.w - 34, 20, 11, pal.second, "left", fit=True)

        if tab == "todo":
            done = sum(item.completed for item in ws.todos)
            total = len(ws.todos)
            c.text(f"{done} of {total} complete", 17, 115, 130, 16, 11, pal.second, "left")
            track = c.w - 171
            c.box(154, 122, track, 4, pal.fill, 2)
            if total and done:
                c.box(154, 122, track * done / total, 4, pal.on, 2)
            for i, (key, label) in enumerate((("all", "All"), ("open", "Open"), ("done", "Done"))):
                active = u.study_todo_filter == key
                c.button(f"study_todo_filter:{key}", 15 + i * 69, 135, 64, 23,
                         label=label, color=accent if active else pal.second,
                         fill_color=pal.fill if active else None)

        data = rows_for(u, tab)
        top = rows_top(u)
        if not data:
            if tab == "todo" and ws.todos:
                empty_title = "All caught up" if u.study_todo_filter == "open" else "Nothing completed yet"
                empty_text = "Select All to see every task."
            c.card(14, top, width, 84, r=14)
            c.glyph(glyph, 42, top + 42, 23, pal.second)
            c.text(empty_title, 66, top + 18, width - 65, 24, 14, pal.text, "left", fit=True)
            c.text(empty_text, 66, top + 43, width - 65, 20, 11, pal.second, "left", fit=True)
            return

        maximum = max(0, len(data) - ROW_LIMIT)
        offset = min(u.list_offset, maximum)
        page = data[offset:offset + ROW_LIMIT]
        card_height = len(page) * ROW_HEIGHT + 4
        c.card(14, top, width, card_height, r=14)
        for i, item in enumerate(page):
            y = top + 2 + i * ROW_HEIGHT
            row_tab = tab
            next_label = ""
            if isinstance(item, tuple):
                row_tab, item, date = item
                if row_tab == "timetable" and date != datetime.max:
                    next_label = f"{date:%b} {date.day} at {date:%H:%M}"
            row_glyph = TOOLS[row_tab][-1]
            status = ""
            complete = False
            toggle = ""
            delete = f"study_delete:{'events' if row_tab == 'calendar' else row_tab}:{item.id}"
            if isinstance(item, TodoItem):
                text, detail = item.title, ""
                complete, toggle, delete = item.completed, f"todo_toggle:{item.id}", f"todo_del:{item.id}"
                if item.due:
                    detail = f"Due {_date(item.due)}"
            elif isinstance(item, TimetableEntry):
                text = item.course
                detail = "  ".join(x for x in (item.day, f"{item.start_time}–{item.end_time}", item.room) if x)
            elif isinstance(item, QuickNote):
                text, detail = item.title, f"Due {_date(item.due)}" if item.due else " ".join(item.body.split()) or "Empty note"
                delete = f"note_del:{item.id}"
            elif isinstance(item, ExamItem):
                text, detail = item.subject, "  ".join(x for x in (_date(item.exam_date), item.room) if x)
                try:
                    days = (datetime.fromisoformat(item.exam_date).date() - datetime.now().date()).days
                    status = "Today" if not days else f"{days}d" if days > 0 else "Past"
                except ValueError:
                    pass
            elif isinstance(item, ReminderItem):
                text, detail = item.title, _date(item.remind_at)
                complete, toggle = item.done, f"rem_toggle:{item.id}"
            else:
                text, detail = item.title, "  ".join(x for x in (_date(item.start_iso), item.location) if x)
            if next_label and isinstance(item, TimetableEntry):
                detail = "  ".join(x for x in (next_label, item.room) if x)
            if toggle:
                hovered = c.hit(toggle, 21, y + 5, 32, 32)
                c.box(27, y + 11, 20, 20, accent if complete else pal.press if hovered else pal.surface_card_solid,
                      10, border=accent if complete else pal.second if hovered else pal.hairline)
                if complete:
                    c.glyph("check", 37, y + 21, 12, ink)
            else:
                c.glyph(row_glyph, 36, y + 21, 15, pal.second)
            right = c.w - (99 if status or tab in ("todo", "notes") else 54)
            if row_tab in ("todo", "notes"):
                edit_key = "todo_edit" if row_tab == "todo" else "note_edit"
                c.button(f"{edit_key}:{item.id}", c.w - 94, y + 7, 44, 28, label="Edit", color=pal.second)
            c.text(text, 56, y + (2 if detail else 0), right - 56, 21 if detail else 42, 14,
                   pal.second if complete else pal.text, "left", fit=True)
            if detail:
                c.text(detail, 56, y + 21, right - 56, 17, 11, pal.second, "left", bold=False, fit=True)
            if status:
                c.text(status, c.w - 92, y + 4, 44, 34, 11, pal.second, "right", fit=True)
            c.button(delete, c.w - 46, y + 7, 26, 28, icon="x", color=pal.second)
            if i + 1 < len(page):
                c.divider(55, y + ROW_HEIGHT, c.w - 76)
        if maximum:
            footer = top + card_height + 4
            if offset:
                c.button("study_scroll_up", 14, footer, 58, 24, label="Up", color=pal.text)
            if offset < maximum:
                c.button("study_scroll_down", c.w - 72, footer, 58, 24, label="Down", color=pal.text)
            c.text(f"{offset+1}–{offset+len(page)} of {len(data)}", 92, footer, c.w - 184, 24, 11, pal.second)
        return

    if view == "Notifications":
        c.heading(S["Notifications"])
        c.button("notif_mark_read", 14, 46, 122, 28, label=S["NotificationsMarkRead"], color=pal.text)
        c.button("notif_clear", 142, 46, 80, 28, label="Clear", color=pal.danger)
        c.text(S["On" if cfg.dnd else "Off"], c.w - 104, 46, 90, 28, 12, pal.amber if cfg.dnd else pal.second, "right")
        if not u.notifications:
            c.text(S["NotificationsEmpty"], 20, 134, c.w - 40, 28, 12, pal.second)
            return
        for idx, notice in enumerate(u.notifications[u.list_offset:u.list_offset+4]):
            ry = 84 + idx * 44
            c.card(14, ry, c.w - 28, 38, r=12)
            c.badge(22, ry + 6, 26, "bell", key="Notifications" if not notice.read else "")
            stamp = datetime.fromtimestamp(notice.created_at).strftime("%H:%M") if notice.created_at else ""
            c.text(notice.title, 56, ry + 3, c.w - 130, 18, 12, pal.text if not notice.read else pal.second, "left", fit=True)
            c.text(notice.detail or notice.kind, 56, ry + 19, c.w - 130, 15, 10, pal.tertiary, "left", bold=False, fit=True)
            c.text(stamp, c.w - 74, ry + 8, 48, 22, 10, pal.second if not notice.read else pal.tertiary, "right")
