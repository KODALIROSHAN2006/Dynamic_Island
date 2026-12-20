"""Qt checks for the original earbud art and missing-battery fallback."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

try:
    from PySide6.QtGui import QImage, QPainter
except ImportError:
    QPainter = None


@unittest.skipUnless(QPainter is not None, "PySide6 is required for render tests")
class TestEarbudNotice(unittest.TestCase):
    def test_vector_earbuds_render_motion_and_low_battery(self) -> None:
        from island.ui.earbuds import draw_device

        def render(age: float | None, low: bool, dark: bool) -> QImage:
            image = QImage(78, 64, QImage.Format.Format_ARGB32)
            image.fill(0)
            with QPainter(image) as painter:
                draw_device(painter, age, low, dark=dark)
            return image

        for dark in (False, True):
            static = render(None, False, dark)
            self.assertGreater(static.pixelColor(29, 25).alpha(), 0)
            self.assertEqual(render(3.2, False, dark), static)
            self.assertNotEqual(render(0.48, False, dark), render(1.67, False, dark))
            self.assertNotEqual(render(0.17, False, dark), static)
            self.assertNotEqual(render(None, True, dark), static)

    def test_connected_art_holds_last_visible_frame_until_notice_closes(self) -> None:
        from island.ui.earbuds import connected_frame_index

        ends = tuple(range(400, 400 + 98 * 40, 40)) + (4920,)
        self.assertEqual(len(ends), 99)
        self.assertEqual(connected_frame_index(ends, 0.0), 6)
        self.assertEqual(connected_frame_index(ends, 0.041), 7)
        self.assertLess(connected_frame_index(ends, 1.0), 86)
        self.assertEqual(connected_frame_index(ends, 3.85), 86)
        self.assertEqual(connected_frame_index(ends, 4.91), 86)
        self.assertEqual(connected_frame_index(ends, 4.32), 86)

    def test_unavailable_battery_is_not_shown_as_zero(self) -> None:
        from island.core.theme import get_palette
        from island.ui.screens.notices import render_notice

        surface = MagicMock()
        surface.pal = get_palette("dark")
        surface.w = 320
        surface.u.motion = False
        surface.u.coordinator = SimpleNamespace(
            headset=("Demo Earbuds", None),
            notice=SimpleNamespace(detail="Connected"),
        )
        render_notice(surface, "Headset")
        labels = [call.args[0] for call in surface.text.call_args_list]
        self.assertIn("Battery n/a", labels)
        self.assertNotIn("0%", labels)
