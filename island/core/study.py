"""Pure-Python Student Productivity models, RFC 5545 ICS parser, Pomodoro tracker, clipboard safety filter, and local smart search."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from .models import atomic_write

Priority = Literal["low", "medium", "high"]
PomodoroPhase = Literal["focus", "short", "long"]

STUDY_TABS: tuple[tuple[str, str], ...] = (
    ("todo", "To-Do"),
    ("notes", "Notes"),
    ("reminders", "Remind"),
    ("calendar", "Calendar"),
)


@dataclass(frozen=True)
class TodoItem:
    id: str
    title: str
    completed: bool = False
    due: str = ""
    priority: Priority = "medium"


@dataclass(frozen=True)
class TimetableEntry:
    id: str
    course: str
    day: str  # Mon..Sun
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    room: str = ""


@dataclass(frozen=True)
class QuickNote:
    id: str
    title: str
    body: str
    updated_at: float = 0.0
    due: str = ""


@dataclass(frozen=True)
class ExamItem:
    id: str
    subject: str
    exam_date: str  # YYYY-MM-DD or YYYY-MM-DD HH:MM
    room: str = ""
    readiness: int = 0


@dataclass(frozen=True)
class AssignmentItem:
    id: str
    title: str
    course: str
    due_date: str
    completed: bool = False
    priority: Priority = "medium"


@dataclass(frozen=True)
class ReminderItem:
    id: str
    title: str
    remind_at: str
    done: bool = False


@dataclass(frozen=True)
class CalendarEvent:
    id: str
    title: str
    start_iso: str
    end_iso: str = ""
    location: str = ""
    description: str = ""
    source: Literal["local", "ics"] = "local"


@dataclass(frozen=True)
class ClipboardEntry:
    id: str
    text: str
    created_at: float
    pinned: bool = False


@dataclass(frozen=True)
class NotificationEntry:
    id: str
    kind: str
    title: str
    detail: str
    created_at: float
    read: bool = False


@dataclass(frozen=True)
class SmartSearchMatch:
    kind: str
    id: str
    title: str
    subtitle: str
    target_view: str


@dataclass
class PomodoroSession:
    """Tracks Pomodoro focus/break phases alongside CountdownTimer."""

    mode: Literal["timer", "pomodoro"] = "timer"
    phase: PomodoroPhase = "focus"
    focus_min: int = 25
    short_min: int = 5
    long_min: int = 15
    completed_focus: int = 0

    def duration_seconds(self, phase: PomodoroPhase | None = None) -> int:
        p = phase or self.phase
        if p == "short":
            return max(60, self.short_min * 60)
        if p == "long":
            return max(60, self.long_min * 60)
        return max(60, self.focus_min * 60)

    def complete_phase(self) -> tuple[PomodoroPhase, str]:
        if self.phase == "focus":
            self.completed_focus += 1
            next_phase: PomodoroPhase = "long" if self.completed_focus % 4 == 0 else "short"
            self.phase = next_phase
            label = "Long Break" if next_phase == "long" else "Short Break"
            return next_phase, f"Focus complete — {label} ready"
        self.phase = "focus"
        return "focus", "Break finished — Back to Focus"


def _unescape_ics(raw: str) -> str:
    return (
        raw.replace("\\n", "\n")
        .replace("\\N", "\n")
        .replace("\\,", ",")
        .replace("\\;", ";")
        .replace("\\\\", "\\")
        .strip()
    )


def _parse_ics_stamp(raw_val: str) -> str:
    val = raw_val.strip()
    if not val:
        return ""
    if re.fullmatch(r"\d{8}", val):
        return f"{val[:4]}-{val[4:6]}-{val[6:8]}"
    match = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?(Z)?", val)
    if match:
        y, mo, d, hh, mm, ss, zulu = match.groups()
        sec = ss or "00"
        iso = f"{y}-{mo}-{d}T{hh}:{mm}:{sec}"
        if zulu:
            try:
                dt = datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).astimezone()
                return dt.strftime("%Y-%m-%d %H:%M")
            except ValueError:
                return f"{y}-{mo}-{d} {hh}:{mm}"
        return f"{y}-{mo}-{d} {hh}:{mm}"
    return val


def parse_ics_calendar(raw_ics: str) -> list[CalendarEvent]:
    """Parse VEVENT entries from an RFC 5545 .ics calendar payload without external dependencies."""
    unfolded = re.sub(r"\r?\n[ \t]", "", raw_ics.replace("\r\n", "\n"))
    lines = unfolded.split("\n")
    events: list[CalendarEvent] = []
    in_event = False
    fields: dict[str, str] = {}

    for line in lines:
        trimmed = line.strip()
        if trimmed == "BEGIN:VEVENT":
            in_event = True
            fields = {}
            continue
        if trimmed == "END:VEVENT":
            if in_event:
                summary = _unescape_ics(fields.get("SUMMARY", "Untitled Event"))
                start_iso = _parse_ics_stamp(fields.get("DTSTART", ""))
                end_iso = _parse_ics_stamp(fields.get("DTEND", ""))
                if summary and start_iso:
                    events.append(
                        CalendarEvent(
                            id=fields.get("UID", "").strip() or f"ics-{uuid4().hex[:10]}",
                            title=summary,
                            start_iso=start_iso,
                            end_iso=end_iso,
                            location=_unescape_ics(fields.get("LOCATION", "")),
                            description=_unescape_ics(fields.get("DESCRIPTION", ""))[:240],
                            source="ics",
                        )
                    )
            in_event = False
            fields = {}
            continue
        if not in_event or ":" not in line:
            continue
        raw_key, raw_val = line.split(":", 1)
        prop_name = raw_key.split(";", 1)[0].strip().upper()
        if prop_name in ("UID", "SUMMARY", "DTSTART", "DTEND", "LOCATION", "DESCRIPTION"):
            fields[prop_name] = raw_val.strip()

    events.sort(key=lambda ev: ev.start_iso)
    return events


_CLIPBOARD_SECRET_RE = re.compile(
    r"(?i)"
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|"
    r"(?:password|passwd|passphrase|secret|api[_ -]?key|access[_ -]?token|refresh[_ -]?token|client[_ -]?secret)\s*[:=]\s*\S+|"
    r"\bbearer\s+[a-z0-9._\-]{12,}|"
    r"\bAIza[0-9A-Za-z\-_]{24,}|"
    r"\bsk-[0-9A-Za-z\-_]{20,}|"
    r"\bgh[pousr]_[0-9A-Za-z]{20,}|"
    r"\bgithub_pat_[0-9A-Za-z_]{24,}|"
    r"\bxox[baprs]-[0-9A-Za-z\-]{16,}|"
    r"\beyJ[A-Za-z0-9_\-]{12,}\.[A-Za-z0-9_\-]{12,}\.[A-Za-z0-9_\-]{12,}"
)
_BARE_TOKEN_RE = re.compile(r"(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9_\-]{24,}")


def looks_sensitive_clipboard_text(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return True
    if _CLIPBOARD_SECRET_RE.search(stripped):
        return True
    if _BARE_TOKEN_RE.fullmatch(stripped):
        return True
    return False


def capture_clipboard_entry(
    entries: Sequence[ClipboardEntry],
    raw_text: str,
    *,
    consent: bool,
    paused: bool,
    now: float,
    max_entries: int = 30,
) -> list[ClipboardEntry]:
    """Append clipboard entry only when opt-in consented, active, and non-sensitive."""
    if not consent or paused:
        return list(entries)
    clean = raw_text.strip()
    if not clean or len(clean) > 4000 or looks_sensitive_clipboard_text(clean):
        return list(entries)

    pinned = [item for item in entries if item.pinned]
    remaining = [item for item in entries if item.text != clean]
    entry = ClipboardEntry(
        id=f"clip-{uuid4().hex[:8]}",
        text=clean,
        created_at=now,
        pinned=any(item.pinned and item.text == clean for item in entries),
    )
    if entry.pinned:
        return [entry, *[item for item in remaining if item.text != clean]][:max_entries]

    unpinned_existing = [item for item in remaining if not item.pinned]
    merged = [*pinned, entry, *unpinned_existing]
    return merged[:max_entries]


def add_notification(
    entries: Sequence[NotificationEntry],
    kind: str,
    title: str,
    detail: str,
    now: float,
    max_entries: int = 40,
) -> list[NotificationEntry]:
    clean_title = title.strip()
    if not clean_title:
        return list(entries)
    note = NotificationEntry(
        id=f"notif-{uuid4().hex[:8]}",
        kind=kind,
        title=clean_title,
        detail=detail.strip(),
        created_at=now,
        read=False,
    )
    return [note, *entries][:max_entries]


@dataclass
class StudyWorkspace:
    todos: list[TodoItem] = field(default_factory=list)
    timetable: list[TimetableEntry] = field(default_factory=list)
    notes: list[QuickNote] = field(default_factory=list)
    exams: list[ExamItem] = field(default_factory=list)
    assignments: list[AssignmentItem] = field(default_factory=list)
    reminders: list[ReminderItem] = field(default_factory=list)
    events: list[CalendarEvent] = field(default_factory=list)
    delivered_alerts: dict[str, str] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> StudyWorkspace:
        ws = cls()
        try:
            raw = json.loads(path.read_bytes())
        except (OSError, ValueError):
            return ws
        if not isinstance(raw, dict):
            return ws

        for row in raw.get("todos") or ():
            if isinstance(row, dict) and isinstance(row.get("title"), str):
                prio = row.get("priority", "medium")
                ws.todos.append(
                    TodoItem(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        title=row["title"],
                        completed=bool(row.get("completed", False)),
                        due=str(row.get("due") or ""),
                        priority=prio if prio in ("low", "medium", "high") else "medium",
                    )
                )
        for row in raw.get("timetable") or ():
            if isinstance(row, dict) and isinstance(row.get("course"), str):
                ws.timetable.append(
                    TimetableEntry(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        course=row["course"],
                        day=str(row.get("day") or "Mon"),
                        start_time=str(row.get("start_time") or "09:00"),
                        end_time=str(row.get("end_time") or "10:00"),
                        room=str(row.get("room") or ""),
                    )
                )
        for row in raw.get("notes") or ():
            if isinstance(row, dict) and isinstance(row.get("title"), str):
                ws.notes.append(
                    QuickNote(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        title=row["title"],
                        body=str(row.get("body") or ""),
                        updated_at=float(row.get("updated_at") or 0.0),
                        due=str(row.get("due") or ""),
                    )
                )
        for row in raw.get("exams") or ():
            if isinstance(row, dict) and isinstance(row.get("subject"), str):
                ws.exams.append(
                    ExamItem(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        subject=row["subject"],
                        exam_date=str(row.get("exam_date") or ""),
                        room=str(row.get("room") or ""),
                        readiness=max(0, min(100, int(row.get("readiness") or 0))),
                    )
                )
        for row in raw.get("assignments") or ():
            if isinstance(row, dict) and isinstance(row.get("title"), str):
                prio = row.get("priority", "medium")
                ws.assignments.append(
                    AssignmentItem(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        title=row["title"],
                        course=str(row.get("course") or ""),
                        due_date=str(row.get("due_date") or ""),
                        completed=bool(row.get("completed", False)),
                        priority=prio if prio in ("low", "medium", "high") else "medium",
                    )
                )
        for row in raw.get("reminders") or ():
            if isinstance(row, dict) and isinstance(row.get("title"), str):
                ws.reminders.append(
                    ReminderItem(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        title=row["title"],
                        remind_at=str(row.get("remind_at") or ""),
                        done=bool(row.get("done", False)),
                    )
                )
        for row in raw.get("events") or ():
            if isinstance(row, dict) and isinstance(row.get("title"), str):
                src = row.get("source", "local")
                ws.events.append(
                    CalendarEvent(
                        id=str(row.get("id") or uuid4().hex[:8]),
                        title=row["title"],
                        start_iso=str(row.get("start_iso") or ""),
                        end_iso=str(row.get("end_iso") or ""),
                        location=str(row.get("location") or ""),
                        description=str(row.get("description") or ""),
                        source="ics" if src == "ics" else "local",
                    )
                )
        delivered = raw.get("delivered_alerts")
        if isinstance(delivered, dict):
            ws.delivered_alerts = {
                key: value for key, value in delivered.items()
                if isinstance(key, str) and isinstance(value, str)
            }
        return ws

    def save(self, path: Path) -> None:
        payload = {
            "version": 1,
            "todos": [asdict(item) for item in self.todos],
            "timetable": [asdict(item) for item in self.timetable],
            "notes": [asdict(item) for item in self.notes],
            "exams": [asdict(item) for item in self.exams],
            "assignments": [asdict(item) for item in self.assignments],
            "reminders": [asdict(item) for item in self.reminders],
            "events": [asdict(item) for item in self.events],
            "delivered_alerts": self.delivered_alerts,
        }
        atomic_write(path, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def import_ics(self, raw_ics: str) -> int:
        parsed = parse_ics_calendar(raw_ics)
        existing_keys = {(ev.title.lower(), ev.start_iso) for ev in self.events}
        added = 0
        for ev in parsed:
            key = (ev.title.lower(), ev.start_iso)
            if key not in existing_keys:
                existing_keys.add(key)
                self.events.append(ev)
                added += 1
        self.events.sort(key=lambda item: item.start_iso)
        return added


def run_local_smart_search(
    query: str,
    workspace: StudyWorkspace,
    clipboard_entries: Sequence[ClipboardEntry] = (),
    screen_commands: Sequence[tuple[str, str]] = (),
    max_results: int = 8,
) -> list[SmartSearchMatch]:
    """Search across Student Study Hub items, clipboard history, and island screens."""
    needle = query.strip().lower()
    if not needle:
        return []
    matches: list[SmartSearchMatch] = []

    for view_key, label in screen_commands:
        if needle in label.lower() or needle in view_key.lower():
            matches.append(
                SmartSearchMatch("Screen", view_key, label, f"Open {label}", view_key)
            )
    for todo in workspace.todos:
        if needle in todo.title.lower() or needle in todo.due.lower():
            matches.append(
                SmartSearchMatch(
                    "To-Do",
                    todo.id,
                    todo.title,
                    f"{'Done' if todo.completed else 'Open'} · {todo.priority}" + (f" · {todo.due}" if todo.due else ""),
                    "StudyHub",
                )
            )
    for exam in workspace.exams:
        if needle in exam.subject.lower() or needle in exam.room.lower():
            matches.append(
                SmartSearchMatch(
                    "Exam",
                    exam.id,
                    exam.subject,
                    f"{exam.exam_date} · {exam.room}".strip(" ·"),
                    "StudyHub",
                )
            )
    for note in workspace.notes:
        if needle in note.title.lower() or needle in note.body.lower():
            matches.append(
                SmartSearchMatch(
                    "Note",
                    note.id,
                    note.title,
                    note.body.strip()[:60] or "Quick note",
                    "StudyHub",
                )
            )
    for cls_item in workspace.timetable:
        if needle in cls_item.course.lower() or needle in cls_item.day.lower() or needle in cls_item.room.lower():
            matches.append(
                SmartSearchMatch(
                    "Class",
                    cls_item.id,
                    cls_item.course,
                    f"{cls_item.day} {cls_item.start_time}-{cls_item.end_time}" + (f" · {cls_item.room}" if cls_item.room else ""),
                    "StudyHub",
                )
            )
    for ev in workspace.events:
        if needle in ev.title.lower() or needle in ev.location.lower():
            matches.append(
                SmartSearchMatch(
                    "Calendar",
                    ev.id,
                    ev.title,
                    f"{ev.start_iso} · {ev.location}".strip(" ·"),
                    "StudyHub",
                )
            )
    for clip in clipboard_entries:
        if needle in clip.text.lower():
            matches.append(
                SmartSearchMatch(
                    "Clipboard",
                    clip.id,
                    clip.text[:48],
                    "Copied snippet",
                    "Clipboard",
                )
            )
    return matches[:max_results]
