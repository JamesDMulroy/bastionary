# pytest software_attest_test.py

import pytest
import requests

def test_software_attest_status_get_success():
    response = requests.get('http://localhost:8080/api/software-attest/status')
    assert response.status_code == 200

def test_software_attest_status_get_failure():
    response = requests.get('http://localhost:8080/api/software-attest/non-existent')
    assert response.status_code == 404
