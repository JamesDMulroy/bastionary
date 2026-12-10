import pytest
from fastapi import HTTPException
from fastapi import FastAPI
import requests

from ..routers.zk_proof_audit import ZKProofAuditRouter

# Test the happy path: 1. GET /api/zk-proof-audit/status returns status as expected

def test_status_endpoint():
    client = TestClient()
    url = "http://testserver.com/api/zk-proof-audit/status"
    response = client.get(url)
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}

# Test the failure path: 1. GET /api/zk-proof-audit/status returns 404 Not Found

def test_status_endpoint_failure():
    client = TestClient()
    url = "http://testserver.com/api/zk-proof-audit/invalid-path"
    response = client.get(url)
    assert response.status_code == 404
    assert "error" in response.json()["detail"]
