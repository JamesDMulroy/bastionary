#!/usr/bin/env python
# pytest -v test_dpop_tokens.py

import numpy as np
import os
import unittest
from test_base import TestBase

class TestDpopTokens:
    def test_dpop_tokens(self):
        # Happy path: create token, bind token, get token, check token
        token = DPopToken()
        token.bind()
        token = token.get_token()
        assert token.is_bound()
        assert not token.is_expired()

    def test_dpop_token_bind_failure(self):
        # Failure path: bind token twice
        token = DPopToken()
        token.bind()
        with self.assertRaises(Exception):
            token.bind()

if __name__ == '__main__':
    suite = unittest.TestSuite([
        TestDpopTokens('test_dpop_tokens'),
        TestDpopTokens('test_dpop_token_bind_failure')
    ])
    runner = unittest.TextTestRunner()
    runner.run(suite)
