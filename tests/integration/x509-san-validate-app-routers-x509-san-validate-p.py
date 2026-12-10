from typing import Dict

import pytest
import requests
from app.routers.x509_san_validate import X509SanValidateRouter

def test_x509_san_validate_happy_path():
    router = X509SanValidateRouter()
    url = 'http://localhost:8000/api/x509-san-validate/status'
    response = requests.get(url)
    assert response.status_code == 200

def test_x509_san_validate_failure_path():
    router = X509SanValidateRouter()
    url = 'http://localhost:8000/api/x509-san-validate/failure-status'
    response = requests.get(url)
    assert response.status_code == 404
