"""test_status.py"""

import pytest
from fastapi import FastAPI

def test_status_active(client):
    app = FastAPI()
    response = client.get("/status/active")
    assert response.status_code == 200
    assert response.json()["status"] == "active"

def test_status_expired(client):
    app = FastAPI()
    response = client.get("/status/expired")
    assert response.status_code == 200
    assert response.json()["status"] == "expired"
    assert response.json()["reason"] == "timeout"
    assert response.json()["timestamp"] == 12345

def test_status_revoked(client):
    app = FastAPI()
    response = client.get("/status/revoked")
    assert response.status_code == 200
    assert response.json()["status"] == "revoked"

def test_status_suspended(client):
    app = FastAPI()
    response = client.get("/status/suspended")
    assert response.status_code == 200
    assert response.json()["status"] == "suspended"

def test_status_paused(client):
    app = FastAPI()
    response = client.get("/status/paused")
    assert response.status_code == 200
    assert response.json()["status"] == "paused"

def test_status_invalid_status(client):
    app = FastAPI()
    response = client.get("/status/invalid")
    assert response.status_code == 404
