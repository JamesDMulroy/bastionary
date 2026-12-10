import pytest
import requests
import json

def test_runtime_seal_status():
    response = requests.get('http://localhost:8000/api/runtime-seal/status')
    assert response.status_code == 200
    assert response.json()['runtime_seal_status'] == 'ok'

def test_runtime_seal_status_not_found():
    response = requests.get('http://localhost:8000/api/runtime-seal/status')
    assert response.status_code == 404
