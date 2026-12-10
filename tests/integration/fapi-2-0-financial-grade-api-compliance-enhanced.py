from __future__ import absolute_import
import unittest
from app.services import dpop_tokens

class TestDPopTokens(unittest.TestCase):
    def test_dpop_token_generation(self):
        token = dpop_tokens.create_token('12345')
        self.assertEqual(token, '12345')

    def test_dpop_token_generation_error(self):
        with self.assertRaises(Exception):
            dpop_tokens.create_token('abc')
