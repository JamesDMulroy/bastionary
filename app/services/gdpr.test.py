#!/usr/bin/env python
# -*- coding: ascii -*-

import numpy as np
from numpy import array

from bastion import gdpr

class TestGdpr:
    def test_happy_path(self):
        data = np.array([1, 2, 3, 4, 5])
        np.testing.assert_array_equal(gdpr(data), 15)

    def test_empty_array(self):
        data = np.array([])
        assert gdpr(data) == 0

    def test_zero_length_array(self):
        data = np.array([1, 1, 1, 1])
        assert gdpr(data) == 0

    def test_zero_sum_array(self):
        data = np.array([-1, -1, -1, -1])
        assert gdpr(data) == 0
