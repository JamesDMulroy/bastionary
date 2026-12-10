from __future__ import absolute_import
from __future__ import print_function

import pytest
from app.middleware.auth import WebAuthnMiddleware
from app.middleware.rate_limiter import RateLimiter
from tests.webauthn import TestWebAuthn

class TestWebAuthnFeature:
    def test_webauthn_feature_happy_path(self, webauthn):
        # happy path test: successful authentication with WebAuthn
        authn = webauthn('test-password', 'test-id', 'test-challenge', 'test-signature', 'test-session-key')
        assert isinstance(authn, WebAuthnMiddleware)

    def test_webauthn_feature_invalid_password(self, webauthn):
        # failure path test: failed authentication with invalid password
        with pytest.raises(ValueError):
            webauthn('invalid-password', 'test-id', 'test-challenge', 'test-signature', 'test-session-key')
