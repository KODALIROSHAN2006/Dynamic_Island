import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from island.model import Settings
from island.shelf import import_previous
from island.strings import MENU
from island.window import Island
from tests.test_core import app


class Restoration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def window(self):
        w = Island(self.root, False)
        self.addCleanup(w.shutdown)
        w.motion = False
        w.frame.stop()
        return w

    def test_target_layout_migration(self):
        uid = "a" * 32
        src = self.root / "shelf-cache" / uid / "sample.txt"
        src.parent.mkdir(parents=True)
        src.write_bytes(b"hello")
        entry = dict(
            uid=uid,
            name=src.name,
            digest=hashlib.sha256(b"hello").hexdigest(),
            created=123,
        )
        (self.root / "shelf.json").write_text(
            json.dumps(dict(version=1, mtime=12, items=[entry]))
        )
        p = self.root / "preferences.json"
        p.write_text(
            json.dumps(
                dict(
                    version=4,
                    scale=115,
                    gap=9,
                    dnd=True,
                    place=dict(
                        name="Vijayawada", region="India", latitude=16.5, longitude=80.6
                    ),
                )
            )
        )
        original = p.read_bytes()
        w = self.window()
        self.assertEqual(w.cfg, Settings.load(p))
        self.assertEqual(w.shelf.file(w.shelf.items[0]).read_bytes(), src.read_bytes())
        w.action("dnd")
        self.assertEqual(original, p.read_bytes())
        self.assertTrue(import_previous(self.root, w.path.parent))
        self.assertFalse(Settings.load(w.path).dnd)
        self.assertFalse(w.shelf.poll.isActive())
        self.assertFalse(w.shelf.refresh.isActive())

    def test_input_and_targets(self):
        w = self.window()
        QTest.mouseClick(w, Qt.MouseButton.LeftButton)
        self.assertEqual(w.view, "IdleBig")
        QTest.mouseClick(w, Qt.MouseButton.LeftButton, pos=QPoint(24, 35))
        self.assertEqual(w.view, "Idle")
        w.panel("Menu")
        w.grab()
        self.assertEqual([h.key for h in w.hits], list(MENU))
        self.assertEqual([h.rect.height() for h in w.hits], [44] * 6)
        self.assertEqual([h.rect.left() for h in w.hits], [8] * 6)
        w.open_page("Settings")
        w.grab()
        self.assertEqual(
            [h.key for h in w.hits if h.key != "Back"],
            ["dnd", "Look", "Transition", "Update"],
        )
        w.open_page("Quick")
        w.engine.light = 60
        w.grab()
        self.assertTrue(
            {
                "Previous",
                "Play",
                "Next",
                "Mute",
                "dnd",
                "Menu",
                "Brightness",
                "Volume",
            }.issubset({h.key for h in w.hits})
        )

    def test_idle_invalidation(self):
        w = self.window()
        with patch("time.time", return_value=10000):
            w.tick()
            with patch.object(w, "adjust", wraps=w.adjust) as adjust:
                for _ in range(20):
                    w.tick()
                adjust.assert_not_called()
                w.engine.camera = True
                w.tick()
                adjust.assert_called_once()
        app.processEvents()

    def test_swipe(self):
        w = self.window()
        with patch.object(w.engine, "control") as control:
            for left, right, expected in [(110, 14, "next"), (14, 110, "previous")]:
                QTest.mousePress(w, Qt.MouseButton.LeftButton, pos=QPoint(left, 17))
                QTest.mouseRelease(w, Qt.MouseButton.LeftButton, pos=QPoint(right, 17))
                control.assert_called_with(expected)

    def test_timer_presets_and_pomodoro(self):
        w = self.window()
        w.cfg.dnd = True
        w.open_page("TimerSet")
        w.grab()
        self.assertEqual(w.target(), (314, 192))
        self.assertIn("StartPomodoro", [h.key for h in w.hits])
        w.action("minute:10")
        w.action("Start")
        self.assertEqual(w.timer.total, 600)
        w.action("Stop")
        w.action("StartPomodoro")
        self.assertEqual((w.pomodoro, w.timer.total), ("Focus", 1500))
        w.timer.end = 0
        w.tick()
        w.dismiss()
        self.assertEqual((w.pomodoro, w.timer.total), ("Break", 300))
        w.timer.end = 0
        w.tick()
        w.dismiss()
        self.assertFalse(w.timer.total or w.pomodoro)

    def test_feed(self):
        from island import releases

        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(releases, "fetch", return_value={"tag_name": "v1.0"}) as fetch,
        ):
            self.assertTrue(releases.latest()["current"])
            fetch.assert_called_once_with(
                "https://api.github.com/repos/KODALIROSHAN2006/Dynamic-Island-for-windows/releases/latest"
            )
