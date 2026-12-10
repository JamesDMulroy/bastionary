#!/usr/bin/env python
import unittest
from .trusted_devices import get_trusted_devices, get_trusted_devices_with_version

class TestTrustedDevices(unittest.TestCase):
    def test_happy_path(self):
        devices = get_trusted_devices()
        self.assertEqual(len(devices), 2)
        self.assertIn("device1", devices)

    def test_edge_case_empty(self):
        self.assertEqual(get_trusted_devices(), [])

    def test_edge_case_none(self):
        self.assertEqual(get_trusted_devices_with_version(None), [])

if __name__ == "__main__":
    unittest.main()
