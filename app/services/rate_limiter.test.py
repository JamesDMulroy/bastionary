# -*- coding: utf-8 -*-

import unittest
import numpy as np
from bastion import rate_limiter

class TestRateLimiter(unittest.TestCase):

    def test_happy_path(self):
        rl = rate_limiter.RateLimiter()
        self.assertTrue(rl.is_available(1))
        self.assertTrue(rl.is_available(2))
        self.assertFalse(rl.is_available(-1))

    def test_zero_initial_capacity(self):
        rl = rate_limiter.RateLimiter(0)
        self.assertFalse(rl.is_available(1))
        self.assertFalse(rl.is_available(2))

    def test_maxed_out_capacity(self):
        rl = rate_limiter.RateLimiter(2)
        rl.use(1)
        rl.use(1)
        self.assertFalse(rl.is_available(1))

if __name__ == '__main__':
    unittest.main()
