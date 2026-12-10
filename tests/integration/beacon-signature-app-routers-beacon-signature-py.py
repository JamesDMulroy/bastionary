# test_routers_beacon_signature.py

import pytest
import requests
from fastapi import FastAPI
from fastapi.test import get_test_server

app = FastAPI()
app.add_api(
    {
        "beacon_signature": {
            "endpoint": "/api/beacon-signature/status",
            "description": "Returns beacon signature status."
        }
    }
)

@pytest.fixture
def api_client():
    return get_test_server(app)

@pytest.fixture
def api_response(api_client):
    return api_client.get("/api/beacon-signature/status")

def test_happy_path(api_response):
    assert api_response.status_code == 200

def test_no_api_response(api_client):
    response = api_client.get("/api/beacon-signature/unknown")
    assert response.status_code == 404
