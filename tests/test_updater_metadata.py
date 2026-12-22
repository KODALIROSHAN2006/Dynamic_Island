"""Regression tests for malformed public release metadata; no network or execution."""

from unittest import TestCase
from unittest.mock import patch

from island.services import updater


class ReleaseMetadataTests(TestCase):
    def test_non_list_asset_collections_fail_clearly(self) -> None:
        for assets in (None, {}, "unexpected", 1):
            with self.subTest(assets=assets), patch.object(
                updater, "fetch_json", return_value=[{"tag_name": "v99.0", "assets": assets}]
            ):
                with self.assertRaisesRegex(ValueError, "verified Windows executable"):
                    updater.check_latest()

    def test_malformed_entries_are_ignored_with_valid_asset(self) -> None:
        valid = {"name": updater.ASSET, "digest": "sha256:" + "0" * 64}
        for invalid in (None, {"name": []}, {"name": {}}, {"digest": "bad"}):
            with self.subTest(invalid=invalid), patch.object(
                updater,
                "fetch_json",
                return_value=[{"tag_name": "v99.0", "assets": [invalid, valid]}],
            ):
                result = updater.check_latest()
                self.assertEqual(result["asset"], valid)

    def test_no_verified_asset_reports_clear_error(self) -> None:
        with patch.object(
            updater, "fetch_json", return_value=[{"tag_name": "v99.0", "assets": [None, {"name": []}]}]
        ):
            with self.assertRaisesRegex(ValueError, "verified Windows executable"):
                updater.check_latest()
