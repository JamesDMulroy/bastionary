#!/usr/bin/env python

import pytest
from fastapi import FastAPI

from app.main import get_app
from app.routers.queue_signing import queue_signing_status

@pytest.fixture
def test_client():
    app = get_app({'TEST': True})
    return FastAPI.test_client(app)

def test_queue_signing_status_success(test_client):
    response = test_client.get('/api/queue-signing/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'success'

def test_queue_signing_status_fail(test_client):
    response = test_client.get('/api/queue-signing/status')
    assert response.status_code == 404
    assert response.json()['status'] == 'error'
