# test_license_attest.py
import pytest
import requests
from app.routers import license_attest

def test_license_attest_status_happy_path():
    response = requests.get('http://localhost:8000/api/license-attest/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_license_attest_status_failure_path():
    response = requests.get('http://localhost:8000/api/license-attest/status')
    assert response.status_code == 500
    assert 'error' in response.json()
