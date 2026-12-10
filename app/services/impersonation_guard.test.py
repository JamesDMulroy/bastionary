"""pytest -q unittest tests/test_impersonation_guard.py

import unittest
import numpy as np
from impersonation_guard import impersonation_guard

class TestImpersonationGuard:
    def test_happy_path(self):
        # Happy path: No impersonation detected.
        guard = impersonation_guard.Guard()
        self.assertFalse(guard.check_impersonation("user1", "user1"))
        self.assertFalse(guard.check_impersonation("user1", "user2"))
        self.assertTrue(guard.check_impersonation("user1", "user1"))

    def test_edge_case_user_same_user(self):
        # Edge case: Same user, different context.
        guard = impersonation_guard.Guard()
        self.assertTrue(guard.check_impersonation("user1", "user1"))

    def test_edge_case_user_different_user(self):
        # Edge case: Different users.
        guard = impersonation_guard.Guard()
        self.assertFalse(guard.check_impersonation("user1", "user2"))

from unittest import TestCase
from unittest import main
if __name__ == "__main__":
    suite = unittest.defaultTestSuite()
    runner = unittest.TextTestRunner()
    runner.run(suite)
"""
