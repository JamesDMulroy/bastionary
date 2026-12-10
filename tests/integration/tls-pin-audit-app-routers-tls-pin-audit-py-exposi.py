from fastapi import FastAPI
import pytest
from fastapi import FastAPI

app = FastAPI()

def test_tls_pin_audit_happy_path():
    client = TestClient(app)
    response = client.get('/api/tls-pin-audit/status')
    assert response.status_code == 200

def test_tls_pin_audit_failure_path():
    client = TestClient(app)
    response = client.get('/api/tls-pin-audit/status')
    assert response.status_code == 500

def test_tls_pin_audit_not_found_path():
    client = TestClient(app)
    response = client.get('/non-existent-path')
    assert response.status_code == 404
