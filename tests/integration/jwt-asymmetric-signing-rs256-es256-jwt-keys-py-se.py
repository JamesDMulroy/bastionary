#!/usr/bin/env 
import json
import jwt
import os
import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import utils
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
import requests
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from pydantic import BaseModel
from fastapi import status
from fastapi import HTTPException
import jwt
from fastapi import security
from fastapi import security
import jwt
from security import jwt_keys
from security import security
from fastapi import status
from fastapi import HTTPException

# Helper functions

def generate_keypair():
    key = rsa.generate_private_key_pair(
        public_exponent=0x10001,  # 17
        key_size=2048
    )
    return key

def generate_jwks():
    private_key, public_key = generate_keypair()
    jwk = jwt_keys.JWK()
    jwk.to_pem(private_key, jwk.private_key)
    jwk.to_pem(public_key, jwk.public_key)
    return jwks

# Tests

def test_jwt_keys():
    key = generate_keypair()
    public_key, private_key = key

    jwks = generate_jwks()

    # Happy-path test
    response = requests.post(
        'http://localhost:8000/api/v1/keys',
        json=jwks
    )
    assert response.status_code == 201
    assert response.json()['kid'] == 'private_key'

    # Failure-path test
    jwks['private_key'] = None
    response = requests.post(
        'http://localhost:8000/api/v1/keys',
        json=jwks
    )
    assert response.status_code == 400

# Security
security.setup()
