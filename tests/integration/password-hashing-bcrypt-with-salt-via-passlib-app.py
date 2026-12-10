from unittest import TestCase

import os
import unittest

import passlib.hash

class TestAuthServices(TestCase):
    def test_happy_path(self):
        from app.services.auth import AuthServices
        self.assertIsNotNone(AuthServices().hash_password('password'))
    def test_failure_path(self):
        from app.services.auth import AuthServices
        with self.assertRaises(Exception):
            AuthServices().hash_password(None)
