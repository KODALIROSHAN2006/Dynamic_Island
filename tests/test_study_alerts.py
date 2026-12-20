import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from island.core.study import (
    AssignmentItem,
    CalendarEvent,
    ExamItem,
    QuickNote,
    ReminderItem,
    StudyWorkspace,
    TimetableEntry,
    TodoItem,
)
from island.core.study_alerts import upcoming_alerts


class StudyAlertTests(unittest.TestCase):
    def test_all_dated_tools_and_weekly_classes_are_eligible(self):
        workspace = StudyWorkspace(
            todos=[TodoItem("a", "Read", due="2027-01-11"),
                   TodoItem("b", "Done", completed=True, due="2027-01-11"),
                   TodoItem("c", "No date")],
            notes=[QuickNote("n", "Read notes", "", due="2027-01-11")],
            assignments=[AssignmentItem("hw", "Assignment", "CS", "2027-01-11")],
            reminders=[ReminderItem("r", "Reminder", "2027-01-11 09:00")],
            exams=[ExamItem("exam", "Exam", "2027-01-11 10:00")],
            events=[CalendarEvent("ev", "Event", "2027-01-11 11:00")],
            timetable=[TimetableEntry("cl", "Class", "Mon", "09:00", "10:00")],
        )
        self.assertFalse(upcoming_alerts(workspace, datetime.fromisoformat("2027-01-09T23:59")))
        earlier = upcoming_alerts(workspace, datetime.fromisoformat("2027-01-10T08:00"))
        self.assertEqual(len(earlier), 6)
        self.assertTrue(all("Tomorrow" in alert.detail for alert in earlier))
        resumed = upcoming_alerts(workspace, datetime.fromisoformat("2027-01-11T08:00"))
        self.assertTrue(all("Today" in alert.detail for alert in resumed))
        self.assertEqual(len(resumed), 6)
        self.assertFalse(upcoming_alerts(workspace, datetime.fromisoformat("2027-01-12T09:00")))

    def test_delivery_persists_but_weekly_class_can_alert_next_week(self):
        workspace = StudyWorkspace(timetable=[TimetableEntry("cl", "Class", "Mon", "09:00", "10:00")])
        now = datetime.fromisoformat("2027-01-10T13:00")
        first = upcoming_alerts(workspace, now)[0]
        workspace.delivered_alerts[first.key] = now.date().isoformat()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "study.json"
            workspace.save(path)
            loaded = StudyWorkspace.load(path)
        self.assertFalse(upcoming_alerts(loaded, now))
        following = upcoming_alerts(loaded, datetime.fromisoformat("2027-01-17T13:00"))
        self.assertEqual(len(following), 1)
        self.assertNotEqual(first.key, following[0].key)

