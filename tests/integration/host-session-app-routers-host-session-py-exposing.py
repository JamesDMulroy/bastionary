"""
import pytest
from fastapi import FastAPI
from fastapi.test import get_test_client

app = FastAPI()

from app.routers.host_session import host_session

def test_host_session_status_get_happy():
    client = get_test_client(app)
    response = client.get("/api/host-session/status")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
    }

def test_host_session_status_get_unauthorized():
    client = get_test_client(app)
    client2 = client.with_access_level("user")
    response = client2.get("/api/host-session/status")
    assert response.status_code == 401
    assert response.json()["message"] == "Access level not found"
"""
