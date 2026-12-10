from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from app import app
from app import routers

@pytest.mark.parametrize("method, url, status_code, content, headers, data, headers_data, json_data")
def test_user_behavior_status_get(test_client: TestClient):
    response = test_client.get("/api/user-behavior/status")
    assert response.status_code == 200
    assert response.content == b"OK"
    assert response.headers == "application/json"
    assert response.json == {"status": "OK"}

@pytest.mark.parametrize("method, url, status_code, content, headers, data, headers_data, json_data")
def test_user_behavior_status_get_unauthorized(test_client: TestClient):
    response = test_client.get("/api/user-behavior/status", headers={"Authorization": "Bearer invalid_token"})
    assert response.status_code == 401
    assert response.content == b"Unauthorized"
    assert response.headers == "application/json"
    assert response.json == {"detail": "Invalid token"}
