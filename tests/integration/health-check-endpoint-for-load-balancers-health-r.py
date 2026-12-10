import pytest
from fastapi import FastAPI
from fastapi.requests import Request
from fastapi.responses import Response, JSONResponse
from fastapi import status
from app import main
from tests.integration.base import IntegrationTestBase
from tests.integration.base import get_test_server
from tests.utils.mock import mock_request
from tests.utils.mock import create_test_server
import app
import json

class TestHealthEndpoint(IntegrationTestBase):
    async def test_health(self, test_server):
        request = mock_request(
            method='GET',
            url='/health',
        )
        response: Response = await get_test_request_response(test_server, request)
        assert response.status_code == 200
        assert response.json()['status'] == "OK"
        assert response.json()['version'] == app.get_version()

    async def test_unavailable(self, test_server):
        request = mock_request(
            method='GET',
            url='/health',
        )
        response: Response = await get_test_request_response(test_server, request)
        assert response.status_code == 503
        assert response.json()['status'] == "UNAVAILABLE"
        assert response.json()['message'] == "Service not available"
