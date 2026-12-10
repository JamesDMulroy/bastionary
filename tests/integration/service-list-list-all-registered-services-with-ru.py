import pytest
from typing import Dict

from fastapi import FastAPI

class TestServicesServiceList:
    async def test_service_list_happy_path(self, client):
        response = await client.get('/services')
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    async def test_service_list_invalid_response(self, client):
        # Intentionally cause a 503 error on the server
        # For example, by commenting out the services endpoint in main.py
        response = await client.get('/services')
        assert response.status_code == 503
