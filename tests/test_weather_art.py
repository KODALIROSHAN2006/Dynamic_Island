"""Verify the published weather code families and bundled weather art."""
import os
import unittest

from PySide6.QtWidgets import QApplication

from island.core.models import Settings
from island.core.strings import SKY
from island.ui.resources import sky, weather_art


class TestWeatherArt(unittest.TestCase):
    def test_weather_code_families_and_daylight_assets(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        cases = {
            "sun": (0, 1), "cloud-sun": (2,), "cloud": (3,),
            "cloud-fog": (45, 48), "cloud-drizzle": (51, 53, 55, 56, 57),
            "cloud-rain": (61, 63, 65, 66, 67, 80, 81, 82),
            "snowflake": (71, 73, 75, 77, 85, 86),
            "cloud-lightning": (95, 96, 99),
        }
        for name, codes in cases.items():
            for code in codes:
                with self.subTest(code=code):
                    self.assertEqual(sky(code, True), name)
                    nighttime = {"sun": "moon", "cloud-sun": "cloud-moon"}.get(name, name)
                    self.assertEqual(sky(code, False), nighttime)
                    for icon_name in (name, nighttime):
                        icon = weather_art(icon_name)
                        self.assertIn(icon_name, SKY)
                        self.assertFalse(icon.isNull())
                        self.assertEqual(icon.toImage().pixelColor(0, 0).alpha(), 0)
        self.assertEqual(len({weather_art(x).cacheKey() for x in ("sun", "cloud-sun", "cloud")}), 3)

    def test_new_profile_has_no_city_and_preserves_legacy_toggle_default(self):
        settings = Settings()
        self.assertIsNone(settings.place)
        self.assertFalse(settings.ai_web_search)
        self.assertTrue(settings.weather_enabled)
