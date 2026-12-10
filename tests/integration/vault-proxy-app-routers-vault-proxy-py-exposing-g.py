from fastapi import FastAPI
import pytest
import aiohttp
import json
from unittest.mock import Mock

app = FastAPI()
from app import routers

def test_vault_proxy_get_status_success():
    # Mocking the vault response
    class MockVault:
        def get_status(self):
            return {'status': 'ok'}

    with Mock() as mock:
        mock.patch_object(routers.Vault, return_value=MockVault())

        client = aiohttp.test.ClientSession()
        response = client.get('http://testserver:8000/api/vault-proxy/status')
        assert response.status == 200
        assert response.headers['Content-Type'] == 'application/json'
        assert response.json() == {'status': 'ok'}

def test_vault_proxy_get_status_failure():
    # Mocking the vault response with a 500 error
    class MockVault:
        def get_status(self):
            raise Exception('Mocked error')

    with Mock() as mock:
        mock.patch_object(routers.Vault, return_value=MockVault())

        client = aiohttp.test.ClientSession()
        response = client.get('http://testserver:8000/api/vault-proxy/status')
        assert response.status == 500
        assert response.headers['Content-Type'] == 'application/json'
        assert response.json()['error'] == 'Internal Server Error'
