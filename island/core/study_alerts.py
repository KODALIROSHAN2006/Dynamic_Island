"""Local study alert windows and durable per-occurrence identities."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .study import StudyWorkspace


@dataclass(frozen=True)
class StudyAlert:
    key: str
    title: str
    detail: str
    due: datetime


def upcoming_alerts(workspace: StudyWorkspace, now: datetime) -> list[StudyAlert]:
    if now.tzinfo is not None:
        now = now.astimezone().replace(tzinfo=None)
    alerts = []

    def add(kind: str, uid: str, title: str, value: str) -> None:
        if not value or not value.strip():
            return
        value = value.strip()
        try:
            due = datetime.fromisoformat(value)
            if due.tzinfo is not None:
                due = due.astimezone().replace(tzinfo=None)
            day_only = len(value) == 10 and value[4:5] == "-"
            if day_only:
                due = due.replace(hour=23, minute=59, second=59, microsecond=999999)
            start = (due - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        except (ValueError, OverflowError, OSError):
            return
        key = f"{kind}:{uid}:{due.isoformat()}"
        if not start <= now <= due or key in workspace.delivered_alerts:
            return
        relative = "Today" if due.date() == now.date() else "Tomorrow"
        detail = f"{kind}: {relative}" + ("" if day_only else f" at {due:%H:%M}")
        alerts.append(StudyAlert(key, title, detail, due))

    for item in workspace.todos:
        if not item.completed:
            add("To Do", item.id, item.title, item.due)
    for note in workspace.notes:
        add("Note", note.id, note.title, note.due)
    for reminder in workspace.reminders:
        if not reminder.done:
            add("Reminder", reminder.id, reminder.title, reminder.remind_at)
    for event in workspace.events:
        add("Event", event.id, event.title, event.start_iso)
    for exam in workspace.exams:
        add("Exam", exam.id, exam.subject, exam.exam_date)
    weekdays = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    for lesson in workspace.timetable:
        try:
            weekday = weekdays.index(lesson.day[:3].title())
            clock = datetime.strptime(lesson.start_time, "%H:%M").time()
            date = now.date() + timedelta(days=(weekday - now.weekday()) % 7)
            occurrence = datetime.combine(date, clock)
            if occurrence < now:
                occurrence += timedelta(days=7)
        except (ValueError, OverflowError):
            continue
        add("Class", lesson.id, lesson.course, occurrence.isoformat())
    return sorted(alerts, key=lambda alert: (alert.due, alert.key))

