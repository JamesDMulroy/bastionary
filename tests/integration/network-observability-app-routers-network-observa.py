import pytest
from fastapi import FastAPI
from fastapi.test.client import TestClient
from app.routers.network_observability import network_observability_router
from app import main

def test_network_observability_status_get_happy_path():
    app = FastAPI()
    app.mount('api', network_observability_router)
    client = TestClient(app)
    response = client.get('/api/network-observability/status')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}

def test_network_observability_status_get_not_found():
    app = FastAPI()
    app.mount('api', network_observability_router)
    client = TestClient(app)
    response = client.get('/api/network-observability/non-existent-status')
    assert response.status_code == 404
