import pytest

from fastapi import FastAPI

from app import log_evidence
from test.util import get_app

app = FastAPI()
app.mount.get("/api/log-evidence/status", log_evidence.status)

def test_status_ok(test_client):
    response = test_client.get("/api/log-evidence/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_status_error(test_client):
    response = test_client.get("/api/log-evidence/status")
    assert response.status_code == 500
    assert response.json() == {"message": "Error"}
