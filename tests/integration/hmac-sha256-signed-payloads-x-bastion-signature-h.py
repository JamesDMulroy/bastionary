# -*- coding: utf-8 -*-

import os
import sys
import base64
import hmac
import hashlib
import pytest

from fastapi import FastAPI
from fastapi import Header
from fastapi import HTTPException

class TestHMACSHA256SignedPayload:
    def test_hmac_sha256_signing(self, app):
        # Create a secret key
        key = "my_secret_key"
        key_bytes = key.encode('utf-8')

        # Get a payload
        payload = {'key': 'value'}

        # Sign the payload
        m = hmac.new(key_bytes, 'message'.encode('utf-8'))
        m.update(b'message')
        signature = m.digest()

        # Set the header
        header = Header({'X-Bastion-Signature': signature})

        # Test the header
        with pytest.raises(HTTPException):
            FastAPI.test_client().request('/path', headers=header)

    def test_hmac_sha256_signing_fails_with_bad_header(self, app):
        # Create a bad signature
        signature = "bad_signature"

        # Set the header
        header = Header({'X-Bastion-Signature': signature})

        # Test the header
        with pytest.raises(HTTPException):
            FastAPI.test_client().request('/path', headers=header)
