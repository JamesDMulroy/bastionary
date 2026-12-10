#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest import TestCase, assert_true
import app.services.dpop_tokens
from typing import Dict, Any

class TestDpopTokenBinding(TestCase):
    def test_dpop_token_binding_happy_path(self):
        dpop_token = app.services.dpop_tokens.generate_dpop_token(0, 1, "https://example.com/endpoint")
        dpop_token_binding = app.services.dpop_tokens.bind_dpop_token(dpop_token, 1, "https://example.com/endpoint")
        self.assertIsNotNone(dpop_token_binding)

    def test_dpop_token_binding_failure_path(self):
        dpop_token = "not_a_real_token"
        with self.assertRaises(app.services.dpop_tokens.DpopTokenError):
            app.services.dpop_tokens.bind_dpop_token(dpop_token, 1, "https://example.com/endpoint")
