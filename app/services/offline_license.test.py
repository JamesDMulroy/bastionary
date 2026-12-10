#!/usr/bin/env python
# -*- coding: utf-8 -*-

from bastion.offline_license import get_license_info
from unittest import TestCase

class TestOfflineLicense(TestCase):
    def test_happy_path(self):
        self.assertEqual(get_license_info("valid_licensing_key"), {
            'license': 'valid',
            'expiration_date': '2050-01-01',
            'license_status': 'active'
        })

    def test_edge_case_empty_key(self):
        self.assertIsNone(get_license_info(""))

    def test_edge_case_non_existent_key(self):
        self.assertEqual(get_license_info("non_existent_licensing_key"), None)
