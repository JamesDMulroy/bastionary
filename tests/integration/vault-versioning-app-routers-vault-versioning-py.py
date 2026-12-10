import requests
import pytest
from app.routers.vault_versioning import Router
from tests.integration import api_test

def test_get_vault_versioning_status_success():
    api_url = 'http://127.0.0.1:8000'
    response = requests.get(f'{api_url}/api/vault-versioning/status')
    assert response.status_code == 200
    assert response.json() == {'message': 'OK'}

def test_get_vault_versioning_status_unavailable():
    api_url = 'http://127.0.0.1:8000'
    response = requests.get(f'{api_url}/api/vault-versioning/status')
    assert response.status_code == 503
    assert response.json() == {'message': 'Service Unavailable'}
