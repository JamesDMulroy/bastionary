import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import JSONWebTokens
from fastapi import responses
from pytest import mark

app = FastAPI()

async def test_log_audit_chain_status_success():
    client = responses.TestClient(app)
    response = await client.get('/api/log-audit-chain/status')
    assert response.status_code == 200
    assert response.json() == {}

async def test_log_audit_chain_status_error():
    client = responses.TestClient(app)
    response = await client.get('/api/log-audit-chain/no-such-path')
    assert response.status_code != 200
    assert response.json() == {}
