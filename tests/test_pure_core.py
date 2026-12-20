"""Cross-platform pure-Python unit tests for domain models, clock, study workspace, clipboard privacy, notifications, and UI layout."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from island.core import strings, theme
from island.core.clock import CountdownTimer, PlaybackClock
from island.core.earbud_notice import NOTICE_SECONDS, bud_pose, charge_progress, matches
from island.core.mascot import BassCompanionState
from island.core.models import Place, Settings, SystemStatus
from island.core.notifications import (
    BluetoothTracker,
    SystemAlertTracker,
    create_toast,
    should_show_toast,
)
from island.core.study import (
    AssignmentItem,
    ExamItem,
    PomodoroSession,
    QuickNote,
    StudyWorkspace,
    TodoItem,
    add_notification,
    capture_clipboard_entry,
    looks_sensitive_clipboard_text,
    parse_ics_calendar,
    run_local_smart_search,
)
from island.ui.screens.common import SIZES, duration, resolve_target_size, shift


class TestModelsAndPersistence(unittest.TestCase):
    def test_invalid_city_and_relay_preserve_other_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            for relay in ("http://localhost.example", "https://host:bad", "https://[",
                          "https://user:password@example.org", "https://example.org/?key=sample"):
                Settings(place=Place("Invalid", "", 91, 0), ai_backend_url=relay,
                         weather_enabled=False, gap=22, clipboard_consent=False).save(path)
                saved = Settings.load(path)
                self.assertEqual(saved.ai_backend_url, "")
                self.assertIsNone(saved.place)
                self.assertFalse(saved.weather_enabled)
                self.assertFalse(saved.clipboard_consent)
                self.assertEqual(saved.gap, 22)

    def test_settings_resilient_field_loading_and_atomic_save(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preferences.json"
            cfg = Settings(
                scale=115,
                gap=12,
                bars="Dots",
                dnd=True,
                place=Place("Mumbai", "India", 19.07, 72.87, 1275339),
            )
            cfg.save(path)
            loaded = Settings.load(path)
            self.assertEqual(loaded, cfg)

            raw = json.loads(path.read_text(encoding="utf-8"))
            raw["place"] = {"name": 123}
            raw["scale"] = 999
            raw["gap"] = -5
            raw["dnd"] = "not-bool"
            path.write_text(json.dumps(raw), encoding="utf-8")

            repaired = Settings.load(path)
            self.assertIsNone(repaired.place)
            self.assertEqual(repaired.scale, 130)
            self.assertEqual(repaired.gap, 0)
            self.assertEqual(repaired.bars, "Dots")
            self.assertFalse(repaired.dnd)

    def test_settings_rejects_booleans_as_ints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefs.json"
            path.write_text(
                json.dumps({"scale": True, "gap": False, "pomodoro_focus_min": True}),
                encoding="utf-8",
            )
            loaded = Settings.load(path)
            self.assertEqual(loaded.scale, 100)
            self.assertEqual(loaded.gap, 8)
            self.assertEqual(loaded.pomodoro_focus_min, 25)

    def test_retired_matrix_backgrounds_migrate_to_new_styles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preferences.json"
            for old, expected in (("Glow", "Nebula Haze"), ("Matrix", "Nebula Haze"),
                                  ("Matrix + Stars", "Falling Stars"), ("Rising Embers", "Rising Embers")):
                path.write_text(json.dumps({"background": old}), encoding="utf-8")
                self.assertEqual(Settings.load(path).background, expected)

    def test_extended_settings_and_mascot_companion_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ext_prefs.json"
            cfg = Settings(
                mode="Normal",
                monitor="active",
                fullscreen_hide=True,
                rim=True,
                accent="Purple",
                lyric_sources=("LRCLIB",),
                activities_enabled=True,
                theme_mode="Light",
                gemini_model="gemini-4-hydrogen",
                ai_web_search=False,
                clipboard_consent=True,
                pomodoro_focus_min=30,
                pomodoro_short_min=10,
                pomodoro_long_min=20,
            )
            cfg.save(path)
            loaded = Settings.load(path)
            self.assertEqual(loaded, cfg)

            raw = json.loads(path.read_text(encoding="utf-8"))
            raw["mode"] = "Economy"
            raw["theme_mode"] = "NeonGreen"
            raw["lyric_sources"] = ["InvalidSource"]
            raw["gemini_model"] = "unknown-model"
            raw["pomodoro_focus_min"] = 999
            path.write_text(json.dumps(raw), encoding="utf-8")

            repaired = Settings.load(path)
            self.assertEqual(repaired.mode, "Normal")
            self.assertEqual(repaired.theme_mode, "Auto")
            self.assertEqual(repaired.gemini_model, "gemini-4-hydrogen")
            self.assertEqual(repaired.pomodoro_focus_min, 90)
            self.assertEqual(repaired.lyric_sources, ())
            raw["lyric_sources"] = ["NetEase", "LRCLIB", "LRCLIB"]
            path.write_text(json.dumps(raw), encoding="utf-8")
            self.assertEqual(Settings.load(path).lyric_sources, ("LRCLIB",))

        self.assertEqual(theme.resolve_theme_name("Auto", True), "dark")
        self.assertEqual(theme.resolve_theme_name("Auto", False), "light")
        self.assertEqual(theme.resolve_theme_name("Light", True), "light")
        self.assertEqual(theme.resolve_theme_name("Dark", False), "dark")
        self.assertFalse(theme.get_palette("light").is_dark)
        self.assertTrue(theme.get_palette("dark").is_dark)
        self.assertEqual(theme.contrast_ink("#FFFFFF"), "#0B0E14")
        self.assertEqual(theme.contrast_ink("#0A84FF"), theme.WHITE)
        self.assertEqual(theme.resolve_accent("Blue", dark=False), theme.LIGHT_BLUE)
        self.assertEqual(theme.resolve_accent("Purple"), theme.PURPLE)
        self.assertEqual(theme.resolve_accent("Album Art", "#123456"), "#123456")

        mascot = BassCompanionState()
        self.assertEqual(mascot.tick(1.0).expression, "awake")
        self.assertEqual(mascot.tick(23.0).expression, "yawn")
        sleep_frame = mascot.tick(26.0)
        self.assertEqual(sleep_frame.expression, "sleep")
        self.assertEqual(sleep_frame.sleep_amount, 1.0)

        mascot.notify_hover(27.0, pointer_x_norm=0.5)
        greet_frame = mascot.tick(27.5)
        self.assertEqual(greet_frame.expression, "happy")
        self.assertEqual(greet_frame.gaze, 0.5)

        mascot.sync_media("track-1", True, 30.0)
        self.assertEqual(mascot.tick(30.1, bass_energy=0.8).expression, "shake")
        self.assertEqual(mascot.tick(31.0, bass_energy=0.8).expression, "enjoy")
        self.assertEqual(mascot.tick(31.0, game_mode=True).expression, "awake")


class TestStudyHubAndClipboard(unittest.TestCase):
    def test_ics_parsing_and_study_workspace_persistence(self) -> None:
        ics = (
            "BEGIN:VCALENDAR\r\n"
            "BEGIN:VEVENT\r\n"
            "UID:evt-101\r\n"
            "SUMMARY:Algorithms\\, Midterm Review\r\n"
            "DTSTART:20260512T140000\r\n"
            "DTEND:20260512T153000\r\n"
            "LOCATION:Hall C\r\n"
            "END:VEVENT\r\n"
            "END:VCALENDAR\r\n"
        )
        events = parse_ics_calendar(ics)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].title, "Algorithms, Midterm Review")
        self.assertEqual(events[0].start_iso, "2026-05-12 14:00")
        self.assertEqual(events[0].location, "Hall C")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "study.json"
            ws = StudyWorkspace(
                todos=[TodoItem("t1", "Finish Linear Algebra", False, "Tomorrow", "high")],
                notes=[QuickNote("n1", "Eigenvalues", "Det(A - lambda*I) = 0", 123.0)],
                exams=[ExamItem("e1", "Physics II", "2026-05-20", "Room 302", 75)],
                assignments=[AssignmentItem("a1", "Lab Report", "PHY202", "2026-05-15", False, "high")],
            )
            added = ws.import_ics(ics)
            self.assertEqual(added, 1)
            self.assertEqual(ws.import_ics(ics), 0)  # deduplicated
            ws.save(path)

            loaded = StudyWorkspace.load(path)
            self.assertEqual(loaded, ws)

            matches = run_local_smart_search("linear", loaded, [], [("StudyHub", "Study Hub")])
            self.assertTrue(any(m.kind == "To-Do" and m.target_view == "StudyHub" for m in matches))

    def test_clipboard_opt_in_and_secret_filtering(self) -> None:
        self.assertTrue(looks_sensitive_clipboard_text("AIzaSyDummyKeyValue123456789012345"))
        self.assertTrue(looks_sensitive_clipboard_text("password=supersecret"))
        self.assertTrue(looks_sensitive_clipboard_text("-----BEGIN RSA PRIVATE KEY-----"))
        self.assertFalse(looks_sensitive_clipboard_text("Review Chapter 4 sorting algorithms"))

        entries = capture_clipboard_entry([], "Safe study snippet", consent=False, paused=False, now=1.0)
        self.assertEqual(entries, [])

        entries = capture_clipboard_entry(entries, "sk-test12345678901234567890", consent=True, paused=False, now=2.0)
        self.assertEqual(entries, [])

        entries = capture_clipboard_entry(entries, "Safe study snippet", consent=True, paused=False, now=3.0)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].text, "Safe study snippet")

        notes = add_notification([], "Timer", "Focus complete", "Short break ready", 10.0)
        self.assertEqual(len(notes), 1)
        self.assertFalse(notes[0].read)

    def test_pomodoro_cycle_transitions(self) -> None:
        pomo = PomodoroSession(mode="pomodoro", focus_min=25, short_min=5, long_min=15)
        self.assertEqual(pomo.duration_seconds(), 1500)
        for idx in range(3):
            phase, _ = pomo.complete_phase()
            self.assertEqual(phase, "short")
            self.assertEqual(pomo.completed_focus, idx + 1)
            back, _ = pomo.complete_phase()
            self.assertEqual(back, "focus")
        fourth_break, _ = pomo.complete_phase()
        self.assertEqual(fourth_break, "long")
        self.assertEqual(pomo.completed_focus, 4)


class TestClockAndTiming(unittest.TestCase):
    def test_countdown_timer_pause_resume_and_stop(self) -> None:
        clock = [100.0]
        timer = CountdownTimer(now_fn=lambda: clock[0])
        timer.start(15)
        self.assertEqual(timer.left(), 15.0)
        clock[0] = 104.5
        self.assertEqual(timer.left(), 10.5)

        timer.toggle()
        clock[0] = 150.0
        self.assertEqual(timer.left(), 10.5)

        timer.toggle()
        clock[0] = 152.0
        self.assertEqual(timer.left(), 8.5)

        timer.stop()
        self.assertEqual(timer.total, 0.0)
        self.assertEqual(timer.left(), 0.0)

    def test_playback_clock_smooth_drift_and_snap(self) -> None:
        pc = PlaybackClock()
        pc.report("trackA", stamp=10.0, value=30.0, rate=1.0)
        self.assertAlmostEqual(pc.read(11.0), 31.0, places=5)

        pc.report("trackA", stamp=11.0, value=31.10, rate=1.0)
        self.assertAlmostEqual(pc.read(11.0), 31.0, places=5)
        self.assertAlmostEqual(pc.read(11.4), 31.50, places=5)

        pc.report("trackA", stamp=12.0, value=60.0, rate=1.0)
        self.assertAlmostEqual(pc.read(12.0), 60.0, places=5)

    def test_layout_sizes_and_formatters(self) -> None:
        self.assertFalse({"RecordSet", "RecordBig"} & SIZES.keys())
        self.assertEqual(SIZES["Idle"], (126, 36))
        self.assertEqual(SIZES["MediaBig"], (398, 262))
        self.assertEqual(SIZES["Resources"], (366, 224))
        self.assertIn("StudyHub", SIZES)
        self.assertIn("Clipboard", SIZES)
        self.assertIn("Notifications", SIZES)
        self.assertEqual(resolve_target_size("Media", timer_total=60), (306, 38))
        self.assertNotIn("Mixer", SIZES)
        self.assertNotIn("Mixer", strings.MENU)
        self.assertEqual(
            resolve_target_size("Picker", picker="bars"),
            (352, 54 + 46 * len(strings.OPTIONS["bars"])),
        )
        self.assertEqual(duration(75), "1:15")
        self.assertEqual(duration(75, full=True), "01:15")
        self.assertEqual(duration(3665), "1:01:05")
        self.assertAlmostEqual(shift(0.03125), 6.0, places=5)
        self.assertAlmostEqual(shift(0.09375), -6.0, places=5)
        self.assertEqual(theme.heat(0), theme.HOT.lower())
        self.assertEqual(theme.heat(60), theme.AMBER.lower())


class TestNotificationsAndTrackers(unittest.TestCase):
    def test_dnd_and_toast_preemption(self) -> None:
        self.assertFalse(should_show_toast("Toast", True, None, 10.0))
        self.assertTrue(should_show_toast("Notice", True, None, 10.0))
        self.assertTrue(should_show_toast("Focus", True, None, 10.0))

        headset = create_toast("Headset", "AirPods", "Connected", 10.0, NOTICE_SECONDS, False, None)
        assert headset is not None
        self.assertFalse(should_show_toast("Volume", False, headset, 11.0))
        self.assertFalse(should_show_toast("Toast", False, headset, 11.0))
        self.assertTrue(should_show_toast("Notice", False, headset, 11.0))

    def test_system_alert_battery_thresholds(self) -> None:
        tracker = SystemAlertTracker()
        sequence = [
            (False, 21, 0),
            (False, 20, 1),
            (False, 19, 0),
            (False, 10, 1),
            (True, 10, 1),
            (True, 100, 1),
            (True, 100, 0),
            (False, 100, 1),
        ]
        for plugged, pct, expected_count in sequence:
            alerts = tracker.update(
                SystemStatus(network=("", ""), charge=(plugged, pct)),
                network_enabled=True,
            )
            self.assertEqual(len(alerts), expected_count)

    def test_bluetooth_tracker_debounce_and_disconnect_pause(self) -> None:
        bt = BluetoothTracker()
        should_pause, alert = bt.process(("AirPods Pro", 80), True, "track1")
        self.assertFalse(should_pause)
        assert alert is not None
        self.assertEqual(alert[0], "Headset")
        self.assertEqual(alert[3], NOTICE_SECONDS)

        should_pause, alert = bt.process(None, True, "track1")
        self.assertFalse(should_pause)
        self.assertIsNone(alert)
        self.assertIsNotNone(bt.headset)

        should_pause, alert = bt.process(None, True, "track1")
        self.assertTrue(should_pause)
        self.assertEqual(bt.paused_source, "track1")
        assert alert is not None
        self.assertEqual(alert[0], "Disconnected")

    def test_earbud_notice_motion_and_reduced_motion(self) -> None:
        self.assertTrue(matches("Test Buds"))
        self.assertFalse(matches("Desk speakers"))
        self.assertGreater(bud_pose(0.17, False).opacity, bud_pose(0.17, True).opacity)
        self.assertLess(bud_pose(0.17, True).opacity, 0.5)
        for right in (False, True):
            pose = bud_pose(None, right)
            self.assertEqual(pose, bud_pose(NOTICE_SECONDS, right))
            start = bud_pose(0.14, right)
            landing = bud_pose(0.48, right)
            hold = bud_pose(1.67, right)
            self.assertLess(start.y, -15.0)
            self.assertGreater(landing.y, 0.0)
            self.assertTrue(-2.0 < hold.y < 0.0)
            self.assertLess(abs(hold.angle), 2.0)
            self.assertLess(start.width_scale, 1.0)
            self.assertEqual(hold.width_scale, 1.0)
            self.assertEqual(pose.opacity, 1.0)
        self.assertEqual(charge_progress(0.1), 0.0)
        self.assertEqual(charge_progress(None), 1.0)
        self.assertEqual(charge_progress(1.0), 1.0)

    def test_icons_catalog_contains_menu_and_weather_icons(self) -> None:
        icons_path = (
            Path(__file__).resolve().parent.parent / "island" / "core" / "icons.json"
        )
        catalog = json.loads(icons_path.read_text(encoding="utf-8"))
        for _, glyph in strings.MENU.values():
            self.assertIn(glyph, catalog)
        for glyph in strings.SKY:
            self.assertIn(glyph, catalog)


if __name__ == "__main__":
    unittest.main()
