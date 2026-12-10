import pytest

from fastapi import status
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ..main import app

client = TestClient(app)

def test_agentic_governance_status_200():
    response = client.get('/api/agentic-governance/status')
    assert response.status_code == status.HTTP_200_OK

def test_agentic_governance_status_400():
    response = client.get('/api/agentic-governance/status?foo=bar')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
