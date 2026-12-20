"""Regression coverage for shared popup routing and suppression."""
from unittest import skipUnless
from unittest.mock import patch

from island.core.models import AudioState
from tests.test_qt_integration import HAS_PYSIDE6, TestQtWindowAndShelf


@skipUnless(HAS_PYSIDE6, "requires Qt")
class TestPopupPaths(TestQtWindowAndShelf):
    def test_hardware_and_system_popups_render_over_open_panels(self):
        w = self.widget()
        w.motion = False
        for page in ("", "IdleBig", "Settings", "Quick"):
            w.page = page
            for kind in ("Charge", "Network", "Audio", "Headset", "Disconnected",
                         "Focus", "Notice", "Toast", "Volume", "Brightness"):
                with self.subTest(page=page, kind=kind):
                    w.coordinator.notice = None
                    if kind == "Headset":
                        w.coordinator.bt.headset = ("My Buds", 70)
                    w.coordinator.toast(kind, "Test notice", "70%")
                    expected = page if page == "Quick" and kind in ("Volume", "Brightness") else kind
                    self.assertEqual(w.resolve(), expected)
                    w.adjust()
                    self.assertFalse(w.grab().isNull())
                    w.coordinator.notice = None
                    self.assertEqual(w.resolve(), page or "Idle")


    def test_switching_audio_output_is_quiet_but_rechecks_bluetooth(self):
        w = self.widget()
        c = w.coordinator
        c.output = AudioState(device="Speakers", endpoint_id="speakers", level=20)
        c.notice = None
        previous_epoch = c.audio_endpoint_epoch
        c.next_due["bt"] = 10.0
        next_device = AudioState(device="OnePlus Nord Buds", endpoint_id="nord", level=34)
        def run_now(_key, _job, accept, _pool, _fail):
            accept(next_device)
        with patch.object(c, "submit_job", side_effect=run_now):
            c.volume()
        self.assertEqual(c.output, next_device)
        self.assertEqual(c.audio_endpoint_epoch, previous_epoch + 1)
        self.assertEqual(c.next_due["bt"], 0.0)
        self.assertTrue(c.stop_event.is_set())
        self.assertIsNone(c.notice)

    def test_game_and_do_not_disturb_still_suppress_notices(self):
        w = self.widget()
        w.page = "Settings"
        w.cfg.dnd = True
        w.coordinator.toast("Charge", "Test", "70%")
        self.assertIsNone(w.coordinator.notice)
        w.cfg.dnd = False
        w.cfg.mode = "Game"
        w.coordinator.toast("Headset", "Test")
        self.assertEqual(w.resolve(), "Settings")
