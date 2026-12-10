"""oauth_revoke.py test scaffold"""
import pytest
from fastapi import FastAPI
from fastapi.test import main
from fastapi.testclient import TestClient

def test_oauth_revoke_status():
    app = FastAPI()
    client = TestClient(app)
    response = client.get('/api/oauth-revoke/status')
    assert response.status_code == 200

def test_oauth_revoke_status_no_access():
    app = FastAPI()
    client = TestClient(app)
    response = client.get('/api/oauth-revoke/status')
    assert response.status_code == 401
