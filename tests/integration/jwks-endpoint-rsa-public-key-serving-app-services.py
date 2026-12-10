# -*- coding: utf-8 -*-
import json
import pytest
from fastapi import HTTPException

def test_jwks_happy_path():
    from app.services.jwks import serve_public_key

    # Test happy path: Get a valid RSA public key
    response = serve_public_key("public_key_123", "keypair_123")
    assert response.status_code == 200

def test_jwks_invalid_key():
    from app.services.jwks import serve_public_key

    # Test failure path: Get an invalid RSA public key
    response = serve_public_key("non-existent_key", "keypair_123")
    assert response.status_code == 404
