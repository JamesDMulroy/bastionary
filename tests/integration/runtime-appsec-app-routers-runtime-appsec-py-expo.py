# test_runtime_appsec.py

import pytest
import requests
from app.routers import runtime_appsec

def test_get_status_success():
    response = requests.get('http://localhost:8000/api/runtime-appsec/status')
    assert response.status_code == 200

def test_get_status_failure():
    response = requests.get('http://localhost:8000/api/runtime-appsec/non-existent-path')
    assert response.status_code == 404
