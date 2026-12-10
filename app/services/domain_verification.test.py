from __future__ import print_function

from unittest import TestCase, main

from bastion.domain_verification import DomainVerification

class TestDomainVerification(TestCase):
    def test_happy_path(self):
        self.assertTrue(DomainVerification('example.com').is_domain_valid())

    def test_ip(self):
        with self.assertRaises(ValueError):
            DomainVerification('127.0.0.1')

    def test_none(self):
        with self.assertRaises(ValueError):
            DomainVerification(None)
