"""Native Study Hub entry dialogs."""
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from PySide6.QtCore import QDate, QDateTime, Qt, QTime
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QTimeEdit,
    QVBoxLayout,
)

from ..core.study import (
    CalendarEvent,
    ExamItem,
    QuickNote,
    ReminderItem,
    TimetableEntry,
    TodoItem,
)
from .dialogs import IslandSheet, dialog_style, uses_dark

SCHEMAS = {
    "todo": ("Add task", "Add a task to your Study Hub list.", ("Task",)),
    "class": ("Add class", "Add a recurring class to your weekly timetable.", ("Course", "Day", "Start", "End", "Room")),
    "note": ("Add note", "Keep a quick note in Study Hub.", ("Title", "Note")),
    "exams": ("Add exam", "Choose a date to start its countdown.", ("Subject", "Date", "Room")),
    "reminders": ("Add reminder", "Choose when the Island should remind you.", ("Reminder", "When")),
    "calendar": ("Add event", "Save an event to your Study Hub calendar.", ("Event", "When", "Location")),
}
PLACEHOLDERS = {
    "Task": "e.g. Review chapter three", "Course": "e.g. Cloud Computing",
    "Room": "Room or online link", "Title": "Give your note a title",
    "Note": "Write or paste your notes here", "Subject": "e.g. Data structures",
    "Assignment": "e.g. Lab report", "Reminder": "What should you remember?",
    "Event": "e.g. Study group", "Location": "Place or online link",
}


def entry(parent: Any, kind: str, *, initial: str = "", initial_due: str = "", initial_body: str = "") -> Any:
    title, subtitle, fields = SCHEMAS[kind]
    if kind == "todo" and initial:
        title, subtitle = "Edit task", "Change the title without resetting its progress."
    if kind == "note" and initial:
        title, subtitle = "Edit note", "Update this note or its reminder date."
    dlg = IslandSheet(parent, title, subtitle)
    widgets: dict[str, Any] = {}
    widget: QComboBox | QDateTimeEdit | QPlainTextEdit | QLineEdit
    for label in fields:
        if label == "Day":
            widget = QComboBox(dlg)
            widget.addItems("Mon Tue Wed Thu Fri Sat Sun".split())
        elif label in ("Start", "End"):
            widget = QTimeEdit(QTime(9 if label == "Start" else 10, 0), dlg)
            widget.setDisplayFormat("HH:mm")
            widget.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        elif label in ("Date", "When"):
            widget = QDateEdit(dlg) if label == "Date" else QDateTimeEdit(dlg)
            widget.setDateTime(QDateTime.currentDateTime())
            widget.setCalendarPopup(True)
            widget.setDisplayFormat("yyyy-MM-dd" if label == "Date" else "yyyy-MM-dd HH:mm")
        elif label == "Note":
            widget = QPlainTextEdit(dlg)
            widget.setFixedHeight(88)
            widget.setPlainText(initial_body)
        else:
            widget = QLineEdit(dlg)
            widget.setMaxLength(240)
        if label in PLACEHOLDERS and isinstance(widget, (QPlainTextEdit, QLineEdit)):
            widget.setPlaceholderText(PLACEHOLDERS[label])
        widgets[label] = widget
        if label not in ("Start", "End"):
            caption = f"{label} (optional)" if label in ("Room", "Location") else label
            dlg.add_field(caption, widget, paste=label == "Note" or label == fields[0] and kind != "note")
        elif label == "End":
            row = QHBoxLayout()
            row.setSpacing(10)
            for part in ("Start", "End"):
                col = QVBoxLayout()
                col.setSpacing(4)
                time_label = QLabel(part, dlg)
                time_label.setObjectName("fieldLabel")
                time_label.setBuddy(widgets[part])
                widgets[part].setAccessibleName(f"{part} time")
                col.addWidget(time_label)
                col.addWidget(widgets[part])
                row.addLayout(col, 1)
            dlg.content.addLayout(row)

    first = widgets[fields[0]]
    if initial and kind in ("todo", "note"):
        first.setText(initial)
        first.selectAll()
    due_toggle = due_field = None
    if kind in ("todo", "note"):
        due_toggle = QCheckBox("Add a due date", dlg)
        dlg.content.addWidget(due_toggle)
        due_field = QDateEdit(dlg)
        due_field.setAccessibleName("Due date")
        due_field.setCalendarPopup(True)
        due_field.setDisplayFormat("yyyy-MM-dd")
        try:
            chosen = datetime.fromisoformat(initial_due).date()
        except ValueError:
            chosen = (datetime.now() + timedelta(days=1)).date()
        due_field.setDate(QDate(chosen.year, chosen.month, chosen.day))
        due_toggle.setChecked(bool(initial_due))
        due_field.setVisible(bool(initial_due))
        due_toggle.toggled.connect(due_field.setVisible)
        dlg.content.addWidget(due_field)
    error = dlg.feedback()
    buttons = dlg.add_buttons("Save changes" if initial else title)
    save = buttons.button(QDialogButtonBox.StandardButton.Save)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)

    def validate(*_args: Any) -> None:
        time_ok = kind != "class" or widgets["Start"].time() < widgets["End"].time()
        error.setText("" if time_ok else "End time must be after start time.")
        error.setVisible(not time_ok)
        save.setEnabled(bool(first.text().strip()) and time_ok)

    first.textChanged.connect(validate)
    if kind == "class":
        for name in ("Start", "End"):
            widgets[name].timeChanged.connect(validate)
    validate()
    dlg.center()
    first.setFocus(Qt.FocusReason.OtherFocusReason)
    try:
        if not dlg.exec() or not save.isEnabled():
            return None
        values = [(w.currentText() if isinstance(w, QComboBox) else w.toPlainText()
                   if isinstance(w, QPlainTextEdit) else w.text()).strip() for w in widgets.values()]
        factory = {"todo": TodoItem, "class": TimetableEntry, "note": QuickNote, "exams": ExamItem, "reminders": ReminderItem, "calendar": CalendarEvent}[kind]
        uid = uuid4().hex
        due = due_field.date().toString("yyyy-MM-dd") if due_field is not None and due_toggle is not None and due_toggle.isChecked() else ""
        if kind == "todo":
            return TodoItem(uid, values[0], due=due)
        if kind == "note":
            return QuickNote(uid, values[0], values[1], updated_at=datetime.now().timestamp(), due=due)
        if kind == "calendar":
            return CalendarEvent(uid, values[0], values[1], location=values[2])
        return factory(uid, *values)
    finally:
        dlg.deleteLater()


def pick_calendar(parent: Any) -> str:
    dlg = QFileDialog(parent)
    dlg.setOption(QFileDialog.Option.DontUseNativeDialog, True)
    dlg.setWindowTitle("Import calendar")
    dlg.setDirectory(str(Path.home()))
    dlg.setNameFilter("Calendar files (*.ics)")
    dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
    dlg.setLabelText(QFileDialog.DialogLabel.Accept, "Import")
    dlg.setStyleSheet(dialog_style(uses_dark(parent)))
    try:
        return dlg.selectedFiles()[0] if dlg.exec() and dlg.selectedFiles() else ""
    finally:
        dlg.deleteLater()

