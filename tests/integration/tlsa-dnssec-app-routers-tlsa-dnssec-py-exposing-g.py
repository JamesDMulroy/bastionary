# import pytest

import pytest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException

from . import app
import aiohttp
import asyncio
import json

from app.routers import tlsa_dnssec

app = FastAPI()

# Define a mock API endpoint for testing
class MockTlsaDnssec:
    def __init__(self):
        self.status = True

    async def get(self):
        return {'status': True}

async def test_tlsa_dnssec_get_success():
    # Mock the API endpoint
    with patch('app.routers.tlsa_dnssec.TlsaDnssec') as mock_api:
        mock_tlsa_dnssec = MockTlsaDnssec()
        mock_api.return_value = mock_tlsa_dnssec

        # Test the API endpoint
        client = aiohttp.ClientSession()
        response = await client.get('http://localhost:8000/api/tlsa-dnssec/status')
        assert response.status == 200
        assert json.loads(await response.text()) == {'status': True}

async def test_tlsa_dnssec_get_failure():
    # Mock the API endpoint to raise an exception
    with patch('app.routers.tlsa_dnssec.TlsaDnssec') as mock_api:
        mock_tlsa_dnssec = MockTlsaDnssec()
        mock_api.return_value = mock_tlsa_dnssec

        # Test the API endpoint
        client = aiohttp.ClientSession()
        response = await client.get('http://localhost:8000/api/tlsa-dnssec/status')
        assert response.status == 500

    # Test that the correct exception is raised
    with patch('app.routers.tlsa_dnssec.TlsaDnssec.get') as mock_get:
        mock_get.side_effect = Exception()
        with pytest.raises(Exception):
            await client.get('http://localhost:8000/api/tlsa-dnssec/status')
