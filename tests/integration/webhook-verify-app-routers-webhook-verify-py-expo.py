import pytest
from fastapi import FastAPI
from fastapi.test import assert_response
from fastapi.test.client import TestClient
from app import app
from main import get_config

@pytest.mark.parametrize(
    "endpoint,expected_status,expected_content",
    [
        ("GET /api/webhook-verify/status", 200, "ok"),
        ("GET /api/webhook-verify/status", 401, "unauthorized"),
    ]
)
def test_webhook_verify(client: TestClient, endpoint: str, expected_status: int, expected_content: str):
    response = client.get(endpoint)
    assert response.status_code == expected_status
    assert response.json() == {"message": expected_content}
