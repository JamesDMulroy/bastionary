#!/usr/bin/env 
import pytest
import requests

API_ROOT = 'http://localhost:8008'
QUANTUM_SAFE_STATUS_URL = f'{API_ROOT}/api/quantum-safe/status'

def test_quantum_safe_status_ok():
    response = requests.get(QUANTUM_SAFE_STATUS_URL)
    assert response.status_code == 200

def test_quantum_safe_status_not_found():
    response = requests.get(QUANTUM_SAFE_STATUS_URL + 'foo')
    assert response.status_code == 404
