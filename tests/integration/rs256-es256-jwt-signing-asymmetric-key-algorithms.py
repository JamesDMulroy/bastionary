import os
import pytest
import json
import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
import services.jwt_keys
import services.auth
import env

def test_jwt_signing():
    key = services.jwt_keys.load_key()
    payload = {"username": "johndoe", "scope": "read"}
    algorithm = env.BASTION_JWT_ALGORITHM
    if algorithm == "RS256":
        algorithm = services.jwt_signing.RS256
    elif algorithm == "ES256":
        algorithm = services.jwt_signing.ES256
    elif algorithm == "Ed25519":
        algorithm = services.jwt_signing.Ed25519
    signature = services.jwt_signing.sign(
        key, algorithm, services.jwt_keys.get_signing_key(), payload
    )
    assert signature != None

def test_jwt_signing_failure():
    key = services.jwt_keys.load_key()
    payload = {"username": "johndoe", "scope": "write"}
    algorithm = env.BASTION_JWT_ALGORITHM
    signature = services.jwt_signing.sign(
        key, algorithm, services.jwt_keys.get_signing_key(), payload
    )
    assert signature == None
