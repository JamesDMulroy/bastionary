# -*- coding: utf-8 -*-
"""
    This file contains unit tests for the password_strength module.
"""

import unittest
import numpy as np
from ..password_strength import check_password_strength

class TestPasswordStrength(unittest.TestCase):
    def test_happy_path(self):
        password = 'StrongPassword123'
        self.assertTrue(check_password_strength(password))

    def test_empty_password(self):
        password = ''
        with self.assertRaises(ValueError):
            check_password_strength(password)

    def test_weak_password(self):
        password = 'WeakPassword'
        with self.assertRaises(ValueError):
            check_password_strength(password)

if __name__ == '__main__':
    unittest.main()
