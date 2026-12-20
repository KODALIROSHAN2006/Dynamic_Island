"""PySide6 and Windows desktop integration tests (skips cleanly where PySide6 is absent)."""

from __future__ import annotations

import math
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from PySide6.QtCore import QMimeData, QPoint, QPointF, QRectF, Qt, QUrl
    from PySide6.QtGui import QImage, QPainter, QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    HAS_PYSIDE6 = True
except ImportError:
    HAS_PYSIDE6 = False

if HAS_PYSIDE6:
    from island.adapters import win_audio
    from island.core import theme
    from island.core.models import Place, Settings
    from island.services import qr, shelf
    from island.ui import resources as res
    from island.ui.window import IslandWindow

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    APP = QApplication.instance() or QApplication([])
else:
    APP = None


@unittest.skipUnless(HAS_PYSIDE6, "PySide6 is required for UI integration tests")
class TestQtWindowAndShelf(unittest.TestCase):
    def widget(self) -> IslandWindow:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        window = IslandWindow(Path(tmp.name), False)
        window.frame.stop()
        window.motion = False
        self.addCleanup(window.shutdown)
        return window

    def test_all_main_pill_backgrounds_are_opaque(self) -> None:
        window = self.widget()
        with patch("island.ui.window.screens.render", return_value=[]):
            for palette in ("Light", "Dark"):
                window.colors = theme.get_palette(palette.lower())
                for view in ("Idle", "IdleBig", "Media", "Timer"):
                    with self.subTest(palette=palette, view=view):
                        window.view = view
                        window.changed = 0.0
                        with patch.object(window, "resolve", return_value=view):
                            window.adjust()
                            image = window.grab().toImage()
                        sample = image.pixelColor(image.width() // 2, image.height() // 2)
                        self.assertEqual(sample.alpha(), 255)

    def test_startup_switch_creates_and_removes_isolated_windows_shortcut(self) -> None:
        import sys

        from island.adapters import win_window

        if sys.platform != "win32":
            self.skipTest("Uses a real Windows shell shortcut in a temporary folder")
        window = self.widget()
        window.autostart_active = False
        with tempfile.TemporaryDirectory(prefix="Island Startup Test ") as tmp:
            link = Path(tmp) / "Dynamic Island for Windows.lnk"
            with (
                patch.object(win_window, "_startup_link_path", return_value=link),
                patch.object(win_window, "_startup_allowed", return_value=True),
                patch.object(win_window, "_registry_autostart", return_value=False),
            ):
                window.action("autostart")
                self.assertTrue(window.autostart_active)
                self.assertTrue(link.is_file())
                self.assertTrue(win_window.autostart_enabled())
                with patch.object(win_window, "_startup_allowed", return_value=False):
                    self.assertFalse(win_window.autostart_enabled())
                window.action("autostart")
                self.assertFalse(window.autostart_active)
                self.assertFalse(link.exists())
                with patch.object(win_window, "_open_shortcut", side_effect=PermissionError):
                    window.action("autostart")
                    self.assertFalse(window.autostart_active)
                    self.assertIsNone(window.coordinator.notice)

    def test_weather_city_click_round_trips_each_result_offline(self) -> None:
        from island.services import weather

        window = self.widget()
        self.assertIsNone(window.cfg.place)
        coord = window.coordinator
        window.cfg.gap = 12
        for query in ("Tirupati", "Vijayawada", "Rangampeta (MBU)", "Mohan Babu University"):
            with self.subTest(query=query), patch.object(weather, "live_places", return_value=[]), patch.object(
                coord, "submit_job", side_effect=lambda key, work, done, **kw: done(work())
            ):
                window.open_page("Place")
                coord.search_city(query)
                expected = coord.results[0]
                self.assertEqual(expected.name, "Rangampeta (MBU)" if query.startswith("Mohan") else query)
                window.action("city:0")
                saved = Settings.load(window.path)
                self.assertEqual(saved.place, expected)
                self.assertEqual(saved.gap, 12)
        window.action("Automatic")
        self.assertIsNone(Settings.load(window.path).place)

    def test_weather_search_debounces_and_cancels_on_back(self) -> None:
        window = self.widget()
        window.open_page("Place")
        with patch.object(window.coordinator, "search_city") as search:
            QTest.keyClicks(window.input, "Tirupati")
            QTest.qWait(400)
            self.assertEqual([c.args[0] for c in search.call_args_list if c.args[0]], ["Tirupati"])
            QTest.keyClicks(window.input, "abc")
            window.back()
            self.assertFalse(window.city_delay.isActive())

    def test_quit_icon_uses_danger_color(self) -> None:
        from island.ui.primitives import Surface

        window = self.widget()
        window.open_page("Settings")
        window.settings_offset = 100
        with patch.object(Surface, "badge", autospec=True) as badge:
            self.assertFalse(window.grab().isNull())
        quit_badge = next(call for call in badge.call_args_list if call.kwargs.get("key") == "Quit")
        self.assertTrue(quit_badge.kwargs["danger"])

    def test_bluetooth_match_opens_connected_and_disconnected_notices(self) -> None:
        from island.adapters.win_system import match_headset
        from island.core.models import AudioState

        window = self.widget()
        coord = window.coordinator
        name = "Headphones (My Buds Stereo)"
        coord.output = AudioState(device=name)
        headset = match_headset(
            name, [("My Buds Hands-Free AG Audio", r"BTH\ABC", None)]
        )
        coord.apply_headset(name, headset, coord.audio_endpoint_epoch + 1)
        self.assertIsNone(coord.notice)
        coord.apply_headset(name, headset, coord.audio_endpoint_epoch)
        self.assertEqual(window.resolve(), "Headset")
        window.adjust()
        self.assertFalse(window.grab().isNull())
        coord.apply_headset(name, None, coord.audio_endpoint_epoch)
        coord.apply_headset(name, None, coord.audio_endpoint_epoch)
        self.assertEqual(window.resolve(), "Disconnected")
        window.adjust()
        self.assertFalse(window.grab().isNull())

    def test_simulated_airplane_mode_with_no_default_output_then_reconnect(self) -> None:
        from unittest.mock import Mock

        from island.adapters import win_system
        from island.core.models import AudioState

        window = self.widget()
        coord = window.coordinator
        name = "Headset (My Buds Hands-Free AG Audio)"
        coord.output = AudioState(device=name)
        buds = win_system.match_headset(name, [("My Buds Stereo", "BTHENUM", 80)])
        coord.apply_headset(name, buds)
        self.assertEqual(window.resolve(), "Headset")
        missing = OSError()
        missing.hresult = -2147023728
        with patch.object(win_audio, "AudioUtilities", Mock()) as audio, patch.object(
            coord, "submit_job", side_effect=lambda key, work, done, *args: done(work())
        ), patch.object(coord, "due", side_effect=lambda key, interval: key == "bt"), patch.object(coord, "live", True):
            audio.GetSpeakers.side_effect = missing
            coord.volume()
            coord.tick()
            coord.tick()
            self.assertEqual(window.resolve(), "Disconnected")
            coord.toast("Network", "Offline")
            self.assertEqual(window.resolve(), "Disconnected")
            with patch.object(win_audio, "adjust_volume", return_value=AudioState(device=name)):
                coord.volume()
            coord.apply_headset(name, None, 0)
            coord.apply_headset(name, buds, coord.audio_endpoint_epoch)
            self.assertEqual(window.resolve(), "Headset")

    def test_battery_does_not_intercept_next_track_swipe(self) -> None:
        from main import preview

        window = self.widget()
        preview(window, "Media")
        window.grab()
        start = QPoint(window.width() - 19, window.height() // 2)
        with patch.object(window.coordinator, "control") as control:
            QTest.mousePress(window, Qt.MouseButton.LeftButton, pos=start)
            QTest.mouseRelease(window, Qt.MouseButton.LeftButton, pos=start - QPoint(70, 0))
            control.assert_called_once_with("next")

    def test_music_layout_omits_battery_and_keeps_equalizer_at_right(self) -> None:
        from island.core.models import SystemStatus
        from island.ui.primitives import Surface
        from island.ui.screens import media

        window = self.widget()
        window.view = "Media"
        window.coordinator.system = SystemStatus(charge=(True, 77))
        window.coordinator.bt.headset = ("Demo buds", 72)
        window.coordinator.bands = [0.3] * 5
        for timer, width in ((0, 224), (60, 306)):
            window.timer.total = timer
            self.assertEqual(window.target(), (width, 38))
            image = QImage(width, 38, QImage.Format.Format_ARGB32_Premultiplied)
            with QPainter(image) as painter:
                surface = Surface(window, painter, width, 38)
                with patch.object(surface, "box") as boxes:
                    media.render_player(surface, compact=True)
                bars = [x.args for x in boxes.call_args_list if len(x.args) >= 5 and
                        x.args[2] == 4 and abs(x.args[3] - 7.2) < .01]
                self.assertEqual(len(bars), 5)
                self.assertEqual(bars[-1][0] + 4, width - 12)

        image = QImage(398, 262, QImage.Format.Format_ARGB32_Premultiplied)
        with QPainter(image) as painter:
            surface = Surface(window, painter, 398, 262)
            with patch.object(surface, "text") as text:
                media.render_player(surface, compact=False)
            self.assertFalse(any(c.args[0] == "72%" for c in text.call_args_list))

    def test_ai_answer_actions_same_size_and_no_collapse(self) -> None:
        window = self.widget()
        window.open_page("AiSearch")
        window.ai_submitted_query = "Sample question"
        window.ai_answer = "Sample answer"
        self.assertFalse(window.grab().isNull())
        hits = {hit.key: hit.rect for hit in window.hits}
        keys = ("ai_copy", "ai_regenerate", "ai_clear")
        self.assertTrue(all(key in hits for key in keys))
        self.assertEqual({(hits[key].width(), hits[key].height()) for key in keys}, {(110.0, 30.0)})
        self.assertNotIn("ai_collapse", hits)
        self.assertIn("Back", hits)

    def test_ai_web_defaults_to_gemini_without_a_toggle(self) -> None:
        from unittest.mock import Mock

        from island.services.ai_search import SearchResult

        window = self.widget()
        window.cfg.ai_web_search = False
        for name, expected in (("gemini", True), ("OpenRouter", False), ("Ollama", False)):
            with self.subTest(provider=name):
                provider = Mock()
                provider.name = name
                provider.search.return_value = SearchResult("Test answer", "test", name)
                window.ai_provider = provider
                window.open_page("AiSettings")
                self.assertFalse(window.grab().isNull())
                self.assertNotIn("ai_web_toggle", {hit.key for hit in window.hits})
                with patch.object(
                    window.coordinator, "submit_job",
                    side_effect=lambda key, work, done, **kw: done(work()),
                ):
                    window.submit_ai_search("A sample question")
                self.assertEqual(provider.search.call_args.kwargs["web_search"], expected)
                self.assertIn("Test answer", window.ai_answer)
                self.assertFalse(window.grab().isNull())
                self.assertNotIn("ai_web_toggle", {hit.key for hit in window.hits})

    def test_quick_controls_render_with_do_not_disturb_on(self) -> None:
        window = self.widget()
        window.cfg.dnd = True
        window.open_page("Quick")
        self.assertFalse(window.grab().isNull())
        self.assertIn("dnd", {hit.key for hit in window.hits})

    def test_appearance_does_not_offer_retired_toggles(self) -> None:
        window = self.widget()
        window.open_page("Look")
        window.grab()
        hits = {hit.key for hit in window.hits}
        self.assertNotIn("glass", hits)
        self.assertNotIn("line_bar", hits)
        self.assertIn("pick:bars", hits)
        self.assertEqual(window.cfg.bars, "Bars")

    def test_player_background_covers_the_lower_popup_and_varies_with_playhead(self) -> None:
        from PySide6.QtGui import QColor

        from island.ui.primitives import Surface
        from island.ui.screens.player_stage import paint_player_stage

        window = self.widget()
        w, h = 398, 264

        def scene(variant: str, phase: float) -> QImage:
            image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(QColor(window.colors.surface_solid))
            with QPainter(image) as painter:
                paint_player_stage(Surface(window, painter, w, h), variant, "#3B9DF0", phase)
            return image

        for palette in ("dark", "light"):
            window.colors = theme.get_palette(palette)
            for variant in ("Nebula Haze", "Falling Stars", "Rising Embers"):
                with self.subTest(palette=palette, variant=variant):
                    a, b = scene(variant, 4), scene(variant, 15)
                    bottom = QRectF(0, 126, w, h - 126).toRect()
                    self.assertNotEqual(a.copy(bottom), b.copy(bottom))
                    self.assertEqual(a, scene(variant, 4))
                    self.assertEqual(a.pixelColor(w // 2, h - 14).alpha(), 255)

    def test_native_study_dialog_persists_input(self) -> None:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QLineEdit, QPlainTextEdit

        from island.core.study import StudyWorkspace

        u = self.widget()

        def fill() -> None:
            dialog = QApplication.activeModalWidget()
            dialog.findChild(QLineEdit).setText("Lecture")
            dialog.findChild(QPlainTextEdit).setPlainText("Read chapter 3")
            dialog.accept()

        QTimer.singleShot(0, fill)
        u.action("study_add_note")
        note = StudyWorkspace.load(u.study_path).notes[0]
        self.assertEqual((note.title, note.body), ("Lecture", "Read chapter 3"))

    def test_study_hub_tools_render_and_save(self) -> None:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QLineEdit

        from island.core.study import (
            AssignmentItem,
            CalendarEvent,
            ExamItem,
            QuickNote,
            ReminderItem,
            StudyWorkspace,
            TimetableEntry,
        )

        u = self.widget()
        u.motion = False
        u.open_page("StudyHub")

        def enter(title: str) -> None:
            dialog = QApplication.activeModalWidget()
            dialog.findChild(QLineEdit).setText(title)
            dialog.accept()

        QTimer.singleShot(0, lambda: enter("Review chapter three"))
        u.action("study_add_todo")
        task = u.study.todos[0]
        QTimer.singleShot(0, lambda: enter("Review chapter four"))
        u.action(f"todo_edit:{task.id}")
        u.action(f"todo_toggle:{task.id}")
        u.action("study_todo_filter:open")
        u.grab()
        self.assertNotIn(f"todo_edit:{task.id}", [hit.key for hit in u.hits])
        u.action("study_todo_filter:done")
        u.grab()
        self.assertIn(f"todo_edit:{task.id}", [hit.key for hit in u.hits])
        saved = StudyWorkspace.load(u.study_path).todos[0]
        self.assertEqual((saved.id, saved.title, saved.completed), (task.id, "Review chapter four", True))
        u.action(f"todo_del:{task.id}")
        self.assertEqual(StudyWorkspace.load(u.study_path).todos, [])

        fixtures = [
            ("timetable", "study_add_class", TimetableEntry("c", "Cloud computing", "Mon", "09:00", "10:00"), "study_delete:timetable:c"),
            ("notes", "study_add_note", QuickNote("n", "Notebook", "Example notes"), "note_del:n"),
            ("exams", "study_add_exams", ExamItem("e", "Algorithms", "2027-01-20"), "study_delete:exams:e"),
            ("reminders", "study_add_reminders", ReminderItem("r", "Bring textbook", "2027-01-20 09:00"), "rem_toggle:r"),
            ("calendar", "study_add_calendar", CalendarEvent("v", "Study group", "2027-01-22 09:00"), "study_delete:events:v"),
        ]
        for tab, add, item, control in fixtures:
            with self.subTest(tab=tab):
                u.action(f"study_tab:{tab}")
                u.grab()
                self.assertIn(add, [hit.key for hit in u.hits])
                with patch("island.ui.window.forms.entry", return_value=item):
                    u.action(add)
                u.grab()
                self.assertIn(control, [hit.key for hit in u.hits])
        u.study.assignments.append(AssignmentItem("a", "Legacy assignment", "Cloud", "2027-01-21"))
        u.save_study()
        u.action("rem_toggle:r")
        saved = StudyWorkspace.load(u.study_path)
        self.assertEqual(saved.assignments[0].id, "a")
        self.assertTrue(saved.reminders[0].done)
        self.assertEqual((saved.timetable[0].id, saved.notes[0].id, saved.exams[0].id, saved.events[0].id), ("c", "n", "e", "v"))

        file = u.study_path.with_name("practice.ics")
        file.write_text("BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:review\nSUMMARY:Review block\nDTSTART:20270123T100000\nEND:VEVENT\nEND:VCALENDAR\n", encoding="utf-8")
        with patch("island.ui.window.forms.pick_calendar", return_value=str(file)):
            u.action("study_import_ics")
        self.assertIn("Review block", [item.title for item in StudyWorkspace.load(u.study_path).events])

        u.action("study_tab:agenda")
        u.grab()
        hits = [hit.key for hit in u.hits]
        self.assertNotIn("study_tab:pomodoro", hits)
        self.assertNotIn("study_tab:assignments", hits)
        self.assertFalse(any(key.startswith("assign_") for key in hits))
        self.assertIn("study_tab:calendar", hits)
        self.assertIn("study_tab:timetable", hits)
        self.assertIn("study_tab:exams", hits)
        self.assertIn("study_delete:timetable:c", hits)
        self.assertIn("study_delete:exams:e", hits)
        self.assertIn("study_delete:events:v", hits)
        u.open_page("TimerSet")
        u.action("timer_mode:Pomodoro")
        self.assertEqual(u.pomodoro.mode, "pomodoro")

    def test_apple_sheets_mask_keys_and_keep_cancel_non_destructive(self) -> None:
        from PySide6.QtWidgets import QDialogButtonBox, QLabel, QLineEdit, QPushButton

        from island.ui.dialogs import IslandSheet

        u = self.widget()
        for provider, openrouter in (("gemini", False), ("openrouter", True)):
            with self.subTest(provider=provider), patch(
                f"island.ui.window.gemini_credentials.write_{provider}_key"
            ) as write, patch.object(u, "refresh_ai_status"), patch.object(u, "make_ai_provider", return_value=u.ai_provider):
                u.configure_ai_key(openrouter=openrouter)
                sheet = QApplication.activeModalWidget()
                self.assertIsInstance(sheet, IslandSheet)
                field = sheet.findChild(QLineEdit)
                self.assertEqual(field.echoMode(), QLineEdit.EchoMode.Password)
                self.assertEqual(field.text(), "")
                buttons = sheet.findChild(QDialogButtonBox)
                save = buttons.button(QDialogButtonBox.StandardButton.Ok)
                self.assertEqual(save.text(), "Save key")
                self.assertTrue(any(b.text() == "Paste" for b in sheet.findChildren(QPushButton)))
                save.click()
                self.assertTrue(sheet.findChild(QLabel, "sheetError").isVisible())
                buttons.button(QDialogButtonBox.StandardButton.Cancel).click()
                write.assert_not_called()
                u.configure_ai_key(openrouter=openrouter)
                sheet = QApplication.activeModalWidget()
                sheet.findChild(QLineEdit).setText("test_fixture_placeholder_1234")
                sheet.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
                write.assert_called_once_with("test_fixture_placeholder_1234")

        u.configure_provider()
        sheet = QApplication.activeModalWidget()
        self.assertEqual(sheet.windowTitle(), "AI Provider")
        sheet.reject()

    def test_clipboard_requires_consent_and_clears(self) -> None:
        u = self.widget()
        self.assertTrue(u.cfg.clipboard_consent)
        u.cfg.clipboard_consent = False
        mime = QMimeData()
        mime.setText("Read chapter three after lunch")
        with patch("island.ui.window.is_private_native_clipboard", return_value=False), patch(
            "island.ui.window.QApplication"
        ) as app:
            cb = app.clipboard.return_value
            cb.mimeData.return_value = mime
            cb.text.return_value = mime.text()
            u._on_clipboard_changed()
            cb.text.assert_not_called()
            u.action("clipboard_consent")
            u._on_clipboard_changed()
            self.assertEqual(len(u.clipboard_items), 1)
            cb.text.assert_called_once()
            u.action("clipboard_consent")
            u._on_clipboard_changed()
            cb.text.assert_called_once()
            self.assertFalse(u.clipboard_items)

    def test_combined_clipboard_saves_image_file_and_pin(self) -> None:
        u = self.widget()
        u.cfg.clipboard_consent = False
        root = u.history.index.parent
        sample = root / "example.txt"
        sample.write_text("sample", encoding="utf-8")
        os.utime(sample, (1, 1))
        image = QImage(8, 8, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.red)
        image_mime = QMimeData()
        image_mime.setImageData(image)
        file_mime = QMimeData()
        file_mime.setUrls([QUrl.fromLocalFile(str(sample))])
        with patch("island.ui.window.is_private_native_clipboard", return_value=False), patch(
            "island.ui.window.QApplication"
        ) as app:
            cb = app.clipboard.return_value
            cb.mimeData.return_value = image_mime
            u._on_clipboard_changed()
            self.assertFalse(u.history.items)
            u.action("clipboard_consent")
            u._on_clipboard_changed()
            cb.mimeData.return_value = file_mime
            u._on_clipboard_changed()
            u.history.pool.submit(lambda: None).result(timeout=5)
            self.assertEqual(len(u.history.items), 2)
            screenshot = next(i for i in u.history.items if i.image)
            u.action("history_pin:" + screenshot.uid)
            u.history.pool.submit(lambda: None).result(timeout=5)
            self.assertTrue(u.history.items[0].pinned)

        with patch("island.shelf.QDrag") as drag:
            u.history.transfer(screenshot.uid, u, "drag")
            payload = drag.return_value.setMimeData.call_args.args[0]
            self.assertTrue(payload.hasImage())
            self.assertTrue(payload.urls()[0].isLocalFile())
        with patch("island.shelf.QApplication") as app:
            u.history.transfer(screenshot.uid, u, "copy")
            payload = app.clipboard.return_value.setMimeData.call_args.args[0]
            self.assertTrue(payload.hasImage())
        u.action("clipboard_clear")
        u.history.pool.submit(lambda: None).result(timeout=5)
        self.assertFalse(u.history.items)

    def test_clipboard_single_panel_preserves_legacy_shelf(self) -> None:
        u = self.widget()
        original = u.shelf.index.parent / "original.txt"
        original.write_text("example", encoding="utf-8")
        os.utime(original, (1, 1))
        u.shelf.ingest(original)
        u.cfg.clipboard_consent = True
        u.open_page("Shelf")  # Legacy shortcut now resolves to the single Clipboard History panel.
        u.grab()
        self.assertEqual(u.page, "Clipboard")
        self.assertFalse(any(hit.key.startswith(("clipboard_tab:", "tile:")) for hit in u.hits))
        u.history.ingest("test copy")
        u.action("clipboard_clear")
        u.history.pool.submit(lambda: None).result(timeout=5)
        self.assertFalse(u.history.items)
        self.assertEqual(len(u.shelf.items), 1)

    def test_recent_clipboard_click_resize_and_persist(self) -> None:
        from island.shelf import Shelf

        u = self.widget()
        u.cfg.clipboard_consent = True
        u.motion = False
        u.open_page("Clipboard")
        self.assertEqual(u.target(), (428, 163))
        for i in range(20):
            text = f"example clipboard text {i}"
            u.history.ingest(text)
            if i + 1 in (4, 10, 20):
                u.adjust()
                self.assertEqual(u.target(), (428, 92 + 77 * ((i + 5) // 5)))

        u.grab()
        tiles = [h for h in u.hits if h.key.startswith("history_copy:")]
        self.assertEqual(len(tiles), 20)
        self.assertEqual(len({h.rect.y() for h in tiles}), 4)
        self.assertEqual(len({h.rect.x() for h in tiles}), 5)
        self.assertEqual(len({h.key for h in tiles}), 20)
        hit = tiles[0]
        w, h = u.target()
        x, y = hit.rect.center().x(), hit.rect.center().y()
        point = QPoint(round(x * u.width() / w), round(y * u.height() / h))
        with patch("island.shelf.QApplication") as app:
            QTest.mouseClick(u, Qt.MouseButton.LeftButton, pos=point)
            self.assertEqual(app.clipboard.return_value.setMimeData.call_args.args[0].text(),
                             "example clipboard text 19")
        # Restart with no pinned items, and then with a mixture of pinned/unpinned.
        root = u.history.index.parent
        empty = Shelf(root, capacity=20, pinned_only=True)
        try:
            self.assertEqual(empty.items, ())
        finally:
            empty.close()
        uid = u.history.items[0].uid
        u.history.toggle_pin(uid)
        u.history.flush()
        self.assertEqual(len(u.history.items), 20)
        reopened = Shelf(root, capacity=20, pinned_only=True)
        try:
            self.assertEqual([item.uid for item in reopened.items], [uid])
        finally:
            reopened.close()

    def test_pomodoro_starts_break_on_dismissal(self) -> None:
        u = self.widget()
        with patch.object(u, "start_timer") as start:
            u.action("StartPomodoro")
            start.assert_called_with(1500)
            u.pomodoro.phase = "short"
            u.dismiss()
            start.assert_called_with(300)

    def test_gestures_navigation_and_idle_repaints(self) -> None:
        u = self.widget()
        before = u.paint_count
        u.coordinator.dirty = False
        u.changed = time.monotonic() - 2.0
        u._minute_changed()
        u.tick()
        u.tick()
        # No spurious idle repaints once settled on the same wall-clock minute.
        self.assertEqual(u.paint_count, before)

        QTest.mouseClick(u, Qt.MouseButton.RightButton)
        self.assertEqual(u.view, "Menu")
        u.grab()
        self.assertEqual(
            [hit.key for hit in u.hits],
            [
                "AiSearch",
                "Look",
                "Clipboard",
                "Qr",
                "Settings",
                "StudyHub",
                "Resources",
                "TimerSet",
                "Weather",
            ],
        )
        QTest.mouseClick(u, Qt.MouseButton.MiddleButton)
        self.assertEqual(u.view, "Quick")
        QTest.keyClick(u, Qt.Key.Key_Escape)
        self.assertEqual(u.view, "Idle")

        QTest.mousePress(u, Qt.MouseButton.LeftButton)
        QTest.qWait(455)
        QTest.mouseRelease(u, Qt.MouseButton.LeftButton)
        self.assertEqual(u.view, "Quick")
        u.close_page()

        u.coordinator.light = 50

        def wheel(x: int) -> None:
            event = QWheelEvent(
                QPointF(x, 12),
                QPointF(x, 12),
                QPoint(),
                QPoint(0, -120),
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.ScrollUpdate,
                False,
            )
            APP.sendEvent(u, event)  # type: ignore[union-attr]

        wheel(15)
        self.assertEqual(u.coordinator.light, 52)
        with patch.object(u.coordinator, "volume") as volume:
            wheel(u.width() - 10)
            u.open_page("Shelf")
            wheel(320)
            volume.assert_called_once_with("step", 2)

    def test_fullscreen_autohide_restores_the_opaque_pill(self) -> None:
        u = self.widget()
        self.assertTrue(u.cfg.fullscreen_hide)
        u.show()
        with patch("island.ui.window.win_window.is_foreground_fullscreen_video", return_value=False) as fullscreen:
            u.update_fullscreen_visibility()
            self.assertTrue(u.isVisible())
            self.assertEqual(u.windowOpacity(), 1.0)
            fullscreen.return_value = True
            u.update_fullscreen_visibility()
            self.assertFalse(u.isVisible())
            fullscreen.return_value = False
            u.update_fullscreen_visibility()
            self.assertTrue(u.isVisible())
            self.assertEqual(u.windowOpacity(), 1.0)
            u.cfg.fullscreen_hide = False
            fullscreen.return_value = True
            u.update_fullscreen_visibility()
            self.assertTrue(u.isVisible())

    def test_paused_fullscreen_video_stays_hidden_until_exit(self) -> None:
        u = self.widget()
        u.show()
        with (
            patch.object(u.coordinator, "live", True),
            patch.object(u.coordinator, "due", return_value=False),
            patch("island.ui.window.win_window.fullscreen_video_candidate", return_value=(10, 20)) as target,
            patch("island.ui.window.win_window.is_foreground_fullscreen_video", return_value=True) as playing,
        ):
            u.update_fullscreen_visibility()
            self.assertFalse(u.isVisible())
            playing.return_value = False
            u.update_fullscreen_visibility()
            self.assertFalse(u.isVisible())
            target.return_value = None
            u.update_fullscreen_visibility()
            self.assertTrue(u.isVisible())

    def test_fullscreen_setting_under_dnd_and_monitor_only_when_needed(self) -> None:
        u = self.widget()
        u.motion = False
        with patch.object(u, "has_multiple_displays", return_value=False):
            u.open_page("Settings")
            u.grab()
            keys = [hit.key for hit in u.hits]
            self.assertEqual(u.target(), (362, 350))
            self.assertFalse(any(key.startswith("SettingsScroll") for key in keys))
            self.assertEqual(keys[keys.index("dnd") + 1], "fullscreen_hide")
            self.assertNotIn("mode_monitor", keys)
            self.assertNotIn("Modes", keys)
            self.assertNotIn("reset_defaults", keys)
            self.assertNotIn("Advanced", keys)
            self.assertNotIn("bass", keys)
            self.assertNotIn("pointer_lyric", keys)
            self.assertNotIn("network_notices", keys)
            self.assertNotIn("clipboard_consent", keys)
            u.action("SettingsScrollDown")
            u.action("SettingsScrollDown")
            u.grab()
            tail_keys = [hit.key for hit in u.hits]
            self.assertIn("Update", tail_keys)
            self.assertEqual(tail_keys[-1], "Quit")
            self.assertNotIn("weather_enabled", tail_keys)
            self.assertNotIn("Qr", tail_keys)
            u.settings_offset = 0
        with patch.object(u, "has_multiple_displays", return_value=True):
            u.adjust()
            u.grab()
            self.assertEqual(u.target(), (362, 392))
            self.assertIn("mode_monitor", [hit.key for hit in u.hits])

    def test_qr_opens_from_main_menu_and_returns_there(self) -> None:
        u = self.widget()
        u.motion = False
        u.open_page("Menu")
        u.grab()
        self.assertIn("Qr", [hit.key for hit in u.hits])
        self.assertEqual(u.hits[0].rect.y(), 36)
        self.assertEqual(u.target()[1] - 33 - 46 * len(u.hits) - 4, 8)
        self.assertNotIn("RecordSet", [hit.key for hit in u.hits])
        self.assertFalse(hasattr(u.coordinator, "obs_client"))
        u.action("Qr")
        self.assertEqual(u.view, "Qr")
        u.back()
        self.assertEqual(u.view, "Menu")

    def test_native_ring_geometry_and_alarm_cleanup(self) -> None:
        for fraction in (1.0, 0.5, 0.1, 0.0):
            image = QImage(320, 320, QImage.Format.Format_ARGB32)
            image.fill(0)
            with QPainter(image) as painter:
                res.draw_ring(painter, QRectF(0, 0, 320, 320), fraction, theme.AMBER)
            count = sum(
                image.pixelColor(
                    round(160 + 140 * math.sin(i * math.tau / 360)),
                    round(160 - 140 * math.cos(i * math.tau / 360)),
                ).alpha()
                > 0
                for i in range(360)
            )
            self.assertAlmostEqual(count / 360, fraction, delta=0.05)

        u = self.widget()
        u.cfg.dnd = True
        with patch.object(u.alarm, "play") as play:
            for i in range(5):
                u.start_timer(15)
                u.timer.end = time.time() - 1
                u.tick()
                self.assertEqual(u.view, "Finished")
                if i == 0:
                    u.finished -= 61
                    u.tick()
                elif i == 1:
                    QTest.mouseClick(u, Qt.MouseButton.LeftButton)
                else:
                    QTest.keyClick(
                        u,
                        [Qt.Key.Key_Return, Qt.Key.Key_Space, Qt.Key.Key_Escape][i % 3],
                    )
                self.assertFalse(u.finished or u.timer.total or u.alarm.buffer)
            play.assert_not_called()

    def test_menu_and_place_persistence(self) -> None:
        u = self.widget()
        u.panel("Menu")
        u.grab()
        settings_index = next(i for i, hit in enumerate(u.hits) if hit.key == "Settings")
        for _ in range(settings_index + 1):
            QTest.keyClick(u, Qt.Key.Key_Down)
        QTest.keyClick(u, Qt.Key.Key_Return)
        self.assertEqual(u.view, "Settings")
        u.action("Transition")
        u.action("choose:0")
        self.assertEqual(u.cfg.transition, "Smooth")
        city = Place("Moscow", "Russia", 55.75, 37.62, 524901)
        u.place(city)
        self.assertEqual(Settings.load(u.path).place, city)

    def test_shelf_filters_and_deduplication(self) -> None:
        from island.shelf import safe

        for text in ("Example sk-or-v1-" + "a" * 64, "Notes github_pat_" + "x" * 28):
            self.assertEqual(safe(text), "")
            self.assertEqual(shelf.sanitize_clipboard_text(text), "")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        with self.subTest("local shelf"):
            root = Path(folder.name)
            service = shelf.ShelfService(root, watch=False)
            self.addCleanup(service.close)
            service.ingest("password=secret_value")
            self.assertEqual(len(service.items), 0)

            sample = root / "sample.txt"
            sample.write_text("hello shelf", encoding="utf-8")
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(sample))])
            self.assertTrue(service.accept(mime))
            service.pool.shutdown(wait=True)
            self.assertEqual(len(service.items), 1)
            self.assertEqual(service.items[0].name, "sample.txt")

    def test_volume_and_qr_decode(self) -> None:
        try:
            import numpy as np
            import zxingcpp
        except ImportError:
            self.skipTest("numpy/zxingcpp required for QR integration test")

        code = zxingcpp.create_barcode("sample", zxingcpp.BarcodeFormat.QRCode)
        pixels = np.asarray(zxingcpp.write_barcode_to_image(code, scale=5))
        h, w = pixels.shape
        image = QImage(
            pixels.tobytes(), w, h, w, QImage.Format.Format_Grayscale8
        ).copy()
        self.assertEqual(qr.decode_qr_image(image), "sample")
        image.fill(0)
        self.assertFalse(qr.decode_qr_image(image))

        if win_audio.AudioUtilities is not None:
            with patch("island.adapters.win_audio.AudioUtilities.GetSpeakers") as speakers:
                ctrl = speakers.return_value.EndpointVolume
                ctrl.GetMasterVolumeLevelScalar.return_value = 0.99
                ctrl.GetMute.return_value = False
                win_audio.adjust_volume("step", 2)
                ctrl.SetMasterVolumeLevelScalar.assert_called_once_with(1.0, None)


if __name__ == "__main__":
    unittest.main()
