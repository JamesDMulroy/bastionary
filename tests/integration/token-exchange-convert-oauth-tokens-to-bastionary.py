from typing import Dict, List

import pytest
import jwt
import requests
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import status
from fastapi import FastAPI
import pytest
import pytest
import requests
import requests
import json
import jwt
import json
import base64
import hashlib
import hmac
import base64
import hashlib
import hmac
import base64
import hmac
import jwt
import json
import base64
import hmac
import requests
import json

# Set up the app
app = FastAPI()

# Set up the OIDC test client
client = requests.Session()

# Set up the secret key for signing
secret = "secret_key_123"

# Set up test data
auth_url = "https://oidc.example.com/auth"
client_id = "client_id_123"
client_secret = "client_secret_123"
user_id = "user_id_123"
user_secret = "user_secret_123"

# Define happy-path test
def test_oidc_exchange_happy_path():
    token = {
        "token": "token_123",
        "expires_at": 1643723900,
        "user_id": user_id,
        "user_secret": user_secret
    }

    # Send the token to the exchange endpoint
    exchange_endpoint = "/exchange/oidc"
    response = client.post(
        f"http://localhost:8000{exchange_endpoint}",
        headers={"Authorization": f"Bearer {token['token']}",
                 "Content-Type": "application/json"},
        data=json.dumps({"token": token})
    )

    # Check that the exchange endpoint returns a 200 status code and
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["user_id"] == user_id

# Define failure-path test
def test_oidc_exchange_failure_path():
    token = {
        "token": "invalid_token_123",
        "expires_at": 1643723900,
        "user_id": user_id,
        "user_secret": user_secret
    }

    # Send the invalid token to the exchange endpoint
    exchange_endpoint = "/exchange/oidc"
    response = client.post(
        f"http://localhost:8000{exchange_endpoint}",
        headers={"Authorization": f"Bearer {token['token']}",
                 "Content-Type": "application/json"},
        data=json.dumps({"token": token})
    )

    # Check that the exchange endpoint returns a 401 status code
    assert response.status_code == 401
    assert response.json()["error"] == "Invalid token"
