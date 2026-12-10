import pytest

from fastapi import FastAPI
from fastapi import Request
from fastapi import APIRoute

from app.routers import sigstore_attest
from app.routers import sigstore_attest

class TestSigstoreAttestAPI:
    async def test_get_sigstore_attest_status_success(self, client):
        # Given
        url = '/api/sigstore-attest/status'
        expected_response = {'status': 'OK'}

        # When
        response = await client.get(url)

        # Then
        assert response.status_code == 200
        assert response.json() == expected_response

    async def test_get_sigstore_attest_status_error(self, client):
        # Given
        url = '/api/sigstore-attest/status'
        expected_response = {'error': 'Not Found'}

        # When
        response = await client.get(url + '/')

        # Then
        assert response.status_code == 404
        assert response.json() == expected_response
