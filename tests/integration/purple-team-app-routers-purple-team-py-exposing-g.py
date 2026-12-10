import pytest
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi import FastAPI

app = FastAPI()
app.add_api(
    {
        "/api/purple-team/status": {
            "get": {"description": "Get purple team status"}
        }
    }
)

client = TestClient(app)

def test_happy_path():
    response = client.get("/api/purple-team/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_failure_path():
    response = client.get("/api/purple-team/missing")
    assert response.status_code == 404
