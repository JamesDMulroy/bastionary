# -*- coding: utf-8 -*-
from __future__ import print_function
import pytest

# test_webauthn
def test_webauthn_happy_path():
    # Create a WebAuthn instance with a test session
    authn = WebAuthnService().get_instance()
    # Set a username, password, and a test challenge
    username = "test_user"
    password = "test_password"
    challenge = "test_challenge"
    # Perform a successful FIDO2 authentication
    assert authn.mfa_verify(username, password, challenge)

# test_webauthn_failure_path
def test_webauthn_failure_path():
    # Create a WebAuthn instance with a test session
    authn = WebAuthnService().get_instance()
    # Set a bad password
    username = "test_user"
    password = "bad_password"
    challenge = "test_challenge"
    # Perform a failed FIDO2 authentication
    assert not authn.mfa_verify(username, password, challenge)
