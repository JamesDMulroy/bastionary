from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import status
from fastapi import Header
from fastapi import Request
from fastapi import responses
from fastapi import APIRoute

app = FastAPI()
from app.utils import identity_proof
from app.routers import api

def mock_fastapi_request(
    method="GET",
    path="/api/identity-proof/status",
    headers=None,
    body=None,
):
    headers = headers or {}
    return Request(
        method=method,
        url="http://localhost" + path,
        headers=headers,
        body=body,
    )

def mock_fastapi_response(
    status_code=200,
    headers=None,
    body=None,
):
    headers = headers or {}
    return responses.HTMLResponse(
        status_code=status_code,
        media_type="application/json",
        headers=headers,
        body=body,
    )

def test_identity_proof_happy_path():
    # Arrange
    headers = {"X-Bastionary-Auth-Id": "12345"}
    response = mock_fastapi_response(
        status_code=200,
        headers=headers,
        body=identity_proof.get_status(),
    )
    # Act
    req = mock_fastapi_request(
        method="GET",
        path="/api/identity-proof/status",
        headers=headers,
    )
    # Assert
    assert response.status_code == 200
    assert response.body == b''

def test_identity_proof_invalid_auth():
    # Arrange
    headers = {}
    response = mock_fastapi_response(
        status_code=401,
        headers=headers,
        body=None,
    )
    # Act
    req = mock_fastapi_request(
        method="GET",
        path="/api/identity-proof/status",
        headers=headers,
    )
    # Assert
    assert response.status_code == 401
    assert response.body == b'Invalid authentication'
