import pytest
import requests
from fastapi import FastAPI
from fastapi import FastAPI

def test_queue_audit_status_get_happy_path():
    # Arrange
    app = FastAPI()
    client = requests.Session()
    response = client.get('http://localhost:8000/api/queue-audit/status')

    # Assert
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_queue_audit_status_get_failure_path():
    # Arrange
    app = FastAPI()
    client = requests.Session()
    response = client.get('http://localhost:8000/api/queue-audit/status', headers={'X-Forwarded-For': 'invalid'})

    # Assert
    assert response.status_code == 401
