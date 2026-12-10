# -*- coding: utf-8 -*-
# pytest -s
from fastapi import FastAPI
from fastapi import status
import pytest
import aiohttp
import json

from app.routers import firewall_audit

app = FastAPI()
app.add_api_route(
    "/api/firewall-audit/status", endpoint="firewall_audit.status"
)
app.add_api_route(
    "/api/firewall-audit/health", endpoint="firewall_audit.health"
)

async def test_status_ok(monkeypatch, aiohttp_client, monkeypatch_logging_level):
    # mock the service
    # this is a very basic test, we can add more test cases
    mock_response = {
        "status": "ok",
    }
    response = await aiohttp_client.get('/api/firewall-audit/status')
    json_response = json.loads(response.text)
    assert response.status == 200
    assert json_response['status'] == 'ok'

async def test_status_error(monkeypatch, aiohttp_client, monkeypatch_logging_level):
    # mock the service and return an error response
    mock_response = {
        "status": "error",
        "code": 500
    }
    response = await aiohttp_client.get('/api/firewall-audit/status')
    json_response = json.loads(response.text)
    assert response.status == 500
    assert json_response['status'] == 'error'
    assert json_response['code'] == 500
