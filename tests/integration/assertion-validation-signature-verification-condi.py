#!/usr/bin/env python
import pytest
import unittest
from app.services import saml_auth, webauthn_service

class TestAuthService(unittest.TestCase):
    def test_happy_path(self):
        # Test that the auth service returns True on successful signature verification
        response = webauthn_service.sign_and_verify('12345678', '12345678')
        assert response == True

    def test_failure_path(self):
        # Test that the auth service returns False on failed signature verification
        response = webauthn_service.sign_and_verify('12345678', 'wrongsecret')
        assert response == False
