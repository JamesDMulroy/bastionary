import pytest

from fastapi import FastAPI
from fastapi import status
from fastapi import Response
from fastapi import JSON

app = FastAPI()

from fastapi.requests import Request

def test_status_endpoint():
    client = TestClient(app)
    response = client.get('/api/network-segment/status')
    assert response.status_code == 200

def test_status_endpoint_fails():
    client = TestClient(app)
    response = client.get('/api/network-segment/does-not-exist')
    assert response.status_code == 404

def test_status_endpoint_fails_422():
    client = TestClient(app)
    response = client.get('/api/network-segment/does-not-exist?query=param')
    assert response.status_code == 422
