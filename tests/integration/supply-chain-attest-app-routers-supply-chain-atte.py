import pytest

from fastapi import FastAPI

from app import settings, database

app = FastAPI()

from . import api, auth

def test_supply_chain_attest_status():
    # Given:
    client = TestClient()

    # When/Then:
    response = client.get('/api/supply-chain-attest/status')
    assert response.status_code == 200

def test_supply_chain_attest_status_unauthenticated():
    # Given:
    client = TestClient()

    # When/Then:
    response = client.get('/api/supply-chain-attest/status', headers={'Authorization': None})
    assert response.status_code == 401
