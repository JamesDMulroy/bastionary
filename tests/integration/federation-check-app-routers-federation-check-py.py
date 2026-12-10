# tests/test_federation_check.py
from flask import Response
import pytest

def test_federation_check_status_get():
    # Happy-path test
    client = TestClient()
    response = client.get('/api/federation-check/status')
    assert response.status_code == 200
    assert response.json == {'status': 'ok'}

def test_federation_check_status_500():
    # Failure-path test
    client = TestClient()
    response = client.get('/api/federation-check/status', follow_redirects=False)
    assert response.status_code == 500
    assert response.json == {'error': 'Internal Server Error'}
