# pytest -s tests/test_vault_quorum.py

import pytest
from fastapi import status
from fastapi.encoders import JSONEncoder
import responses
from unittest.mock import Mock
from unittest import TestCase

from app.routers.vault_quorum import VaultQuorumAPI

class TestVaultQuorumAPI(TestCase):
    async def test_get_vault_quorum_status(self):
        # Mock requests
        with responses.RequestsMock() as requests_mock:
            responses.add_mocker('GET', 'https://example.com/vault/quorum/status')
            responses.add_mocker('GET', 'https://example.com/vault/quorum/endpoint1')
            responses.add_mocker('GET', 'https://example.com/vault/quorum/endpoint2')

            # Mock responses
            responses.add('GET', 'https://example.com/vault/quorum/status', status_code=200, content={'status': 'ok'})
            responses.add('GET', 'https://example.com/vault/quorum/endpoint1', status_code=200, content='{"endpoint1":"ok}')
            responses.add('GET', 'https://example.com/vault/quorum/endpoint2', status_code=500, content='{"status":"error}')

            # Test get_vault_quorum_status
            api = VaultQuorumAPI()
            response = await api.get_vault_quorum_status()
            assert response.status_code == 200
            assert response.json()['status'] == 'ok'

    async def test_get_vault_quorum_status_failure(self):
        # Mock requests
        with responses.RequestsMock() as requests_mock:
            responses.add('GET', 'https://example.com/vault/quorum/status', status_code=500, content='{"status":"error"')

            # Test get_vault_quorum_status
            api = VaultQuorumAPI()
            response = await api.get_vault_quorum_status()
            assert response.status_code == 500
            assert response.json()['status'] == 'error'
