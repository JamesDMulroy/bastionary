# -*- coding: utf-8 -*-

from __future__ import generators

import unittest
import numpy as np
import adaptive_mfa

class Testadaptive_mfa:
    def test_happy_path(self):
        np.random.seed(0)
        a = adaptive_mfa.adaptive_mfa(np.random.rand(5, 5))
        assert len(a) == 5
        assert a[-1, -1] == 1.0000000  # check last element

    def test_edge_case_zero(self):
        with self.assertRaises(ZeroDivisionError):
            adaptive_mfa.adaptive_mfa(np.random.rand(5, 0))

    def test_edge_case_empty(self):
        with self.assertRaises(ValueError):
            adaptive_mfa.adaptive_mfa(np.random.rand(0, 5))
