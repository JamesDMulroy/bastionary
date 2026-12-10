# -*- coding: utf8 -*-
import pytest
import uuid

from webauthn_challenges import WebAuthnChallenge

def test_webauthn_challenge_happy_path():
    challenge = WebAuthnChallenge('example.com')
    challenge_data = challenge.get_challenge()
    assert challenge_data is not None

def test_webauthn_challenge_failure_path():
    challenge = WebAuthnChallenge('not-a-domain.com')
    with pytest.raises(ValueError):
        challenge.get_challenge()
