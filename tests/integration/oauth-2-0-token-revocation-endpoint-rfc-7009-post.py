import pytest
from unittest.mock import patch, Mock
from fastapi import FastAPI
from fastapi import HTTP
from fastapi import status
from fastapi import exceptions
from fastapi import json
from fastapi import responses
from fastapi import status
from fastapi import FastAPI
from fastapi import responses
from fastapi import Request
from fastapi import HTTPException
from fastapi import exceptions
from fastapi import responses
from fastapi import status
from fastapi import Request
from fastapi import json
from fastapi import HTTPException
from fastapi import status
from fastapi import exceptions
import unittest
import requests
import base64
from datetime import datetime

app = FastAPI()

def test_revoke_happy_path():
    # Arrange
    token = "my_token"
    token_jti = "jti_123"
    app.add_middleware(oidc.Middleware())
    client = requests.Client()

    # Act
    response = client.post(
        url="http://localhost:8000/oidc/revoke",
        headers={"Authorization": f"Bearer {token}"},
        params={"jti": token_jti}
    )

    # Assert
    assert response.status_code == status.HTTP_FOUND
    assert response.json["status"] == "ok"

def test_revoke_no_token():
    # Arrange
    app.add_middleware(oidc.Middleware())
    client = requests.Client()

    # Act
    response = client.post(
        url="http://localhost:8000/oidc/revoke",
        params={"jti": "no_token"}
    )

    # Assert
    assert response.status_code == status.HTTP_BAD_REQUEST
    assert response.json["error"] == "Missing authentication token"
