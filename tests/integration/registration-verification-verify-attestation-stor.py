# -*- coding: utf8 -*-
import os
import pytest
from datetime import datetime
from fastapi import FastAPI
import pytest
import hashlib
import json
from cryptography import public_key_encryption
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import status
from fastapi import status_codes
from webauthn import WebAuthn, WebAuthnCredentialDB
from fastapi import FastAPI
from webauthn import WebAuthnCredential
from webauthn import WebAuthnOptions
from webauthn import WebAuthnRegistration
from webauthn import WebAuthnRegistrationError
import secrets
import base64
import webauthn
import webauthn
import unittest

class TestWebAuthnRegistration:
    def test_webauthn_registration_verify_success(self):
        app = FastAPI()
        app.mount("/authn", WebAuthn())
        with webauthn.WebAuthnDB()  as db:
            db.store("username", "password")
            credential = db.get("username")
            assert credential != None

    def test_webauthn_registration_verify_fail(self):
        app = FastAPI()
        app.mount("/authn", WebAuthn())
        with webauthn.WebAuthnDB()  as db:
            with pytest.raises(WebAuthnRegistrationError):
                db.store("username", "bad_password")
