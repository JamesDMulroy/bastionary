# -*- coding: utf-8 -*-
import json
import requests
import pytest

from app.routers import otp_token

@pytest.fixture
def test_client():
    return requests.Session()

def test_get_status_200(test_client):
    response = test_client.get('/api/otp-token/status')
    assert response.status_code == 200
    assert response.json == {'status': 'active'}

def test_get_status_403(test_client):
    response = test_client.get('/api/otp-token/status')
    response.raise_for_403 = True
    assert response.status_code == 403
