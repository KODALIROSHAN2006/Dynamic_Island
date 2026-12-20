"""Regression tests for identity matching when the audio name is generic."""
from unittest import TestCase

from island.adapters.win_system import headset_for_endpoint


class TestBluetoothEndpointIdentity(TestCase):
    endpoint_id = "{0.0.0.00000000}.{12345678-1234-1234-1234-123456789012}"
    endpoint = "SWD\\MMDEVAPI\\" + endpoint_id

    def test_generic_name_matches_same_container_only(self) -> None:
        buds = r"BTHENUM\DEV_ABC"
        other = r"BTHENUM\DEV_DEF"
        rows = [("Headphones", self.endpoint, None), ("My Buds", buds, 72), ("Other Buds", other, 14)]
        containers = {self.endpoint: "{shared}", buds: "shared", other: "other"}
        self.assertEqual(headset_for_endpoint("Headphones", self.endpoint_id, rows, containers), ("My Buds", 72))

    def test_generic_name_does_not_match_unrelated_bluetooth_from_wired_output(self) -> None:
        wired = r"USB\WIRED"
        other = r"BTHENUM\DEV_DEF"
        rows = [("Headphones", self.endpoint, None), ("Wired", wired, None), ("Other Buds", other, 14)]
        containers = {self.endpoint: "shared", wired: "shared", other: "other"}
        self.assertIsNone(headset_for_endpoint("Headphones", self.endpoint_id, rows, containers))
