# -*- coding: utf-8 -*-
"""
    Integration tests for /api/watchtower-alert/status API endpoint.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi import HTTPException

app = FastAPI()
from app import router as watchtower_alert

# Test the happy path.
def test_watchtower_status_happy_path():
    client = TestClient(app)
    resp = client.get("/api/watchtower-alert/status")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

# Test the error path.
def test_watchtower_status_error_path():
    client = TestClient(app)
    # Return a 404.
    resp = client.get("/api/watchtower-alert/status/404")
    assert resp.status_code == 404
    assert "not found" in resp.reason
