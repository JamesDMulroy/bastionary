# -*- coding: utf8 -*-
import json
import pytest
from httpx import AsyncClient
from fastapi import FastAPI
from fastapi import Depends
from fastapi import HTTPException
from fastapi import FastAPI
from app import router
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncEngine, async_session

# Create a test app
class TestApp(FastAPI):
    def __init__(self):
        super().__init__()

# Define test data
test_data = {
    'id': 1,
    'status': 'revoke'
}

# Define test session
@pytest.fixture
def test_session():
    return {'id': 1, 'status': 'revoke'}

# Test happy-path
async def test_revoke_status(test_session):
    async with TestApp(test_session) as client:
        response = await client.get('/api/session-revoke/status')
        assert response.status_code == 200
        assert response.json() == {'status': test_data['status']}

# Test failure-path: missing status
async def test_revoke_status_missing_status():
    async with TestApp() as client:
        response = await client.get('/api/session-revoke/status')
        assert response.status_code == 400
        assert response.json() == {'error': 'bad request'}

# Test failure-path: bad session ID
async def test_revoke_status_bad_session_id():
    async with TestApp(test_session) as client:
        response = await client.get('/api/session-revoke/status/2')
        assert response.status_code == 404
        assert response.json() == {'error': 'not found'}

# Test failure-path: server error
async def test_revoke_status_server_error():
    async with TestApp(test_session) as client:
        async def mock_get_revoke_status(*args):
            raise Exception('server error')
        client.get_revoke_status = mock_get_revoke_status
        response = await client.get('/api/session-revoke/status')
        assert response.status_code == 500
        assert response.json() == {'error': 'server error'}
