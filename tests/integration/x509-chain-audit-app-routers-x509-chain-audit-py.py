from __future__ import division, print_function
from typing import List

import pytest
from fastapi import status, HTTPException
from fastapi import APIRouter
from fastapi import FastAPI

# Mocking FastAPI for unit testing
app = FastAPI()
app.config.suppress_logger = True
router = APIRouter()
router.include_router(x509_chain_audit.router)
x509_chain_audit.app = app

def test_get_x509_chain_audit_status_success():
    client = TestClient()

    client.request.path = "/api/x509-chain-audit/status"
    client.request.method = "GET"
    client.headers = {"Accept": "application/json"}

    response = client.get()

    assert response.status_code == 200

def test_get_x509_chain_audit_status_unauthorized():
    client = TestClient()

    client.request.path = "/api/x509-chain-audit/status"
    client.request.method = "GET"
    client.headers = {"Accept": "application/json", "Authorization": "Bearer invalid-token"}
    response = client.get()

    assert response.status_code == 401
    assert 'Invalid token' in str(response.content)
