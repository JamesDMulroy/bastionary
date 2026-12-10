import json
import pytest
import requests
from fastapi import status_codes
from fastapi import FastAPI
from pytest import mark

app = FastAPI()
app.add_api("/api/hash-chain/status")

def test_hash_chain_status_success():
    response = requests.get('http://localhost:8000/api/hash-chain/status')
    assert response.status_code == 200

def test_hash_chain_status_invalid_status_code():
    response = requests.get('http://localhost:8000/api/hash-chain/status')
    assert response.status_code == 400

def test_hash_chain_status_unauthorized():
    response = requests.get('http://localhost:8000/api/hash-chain/status', headers={'Authorization': 'Bearer invalid'})
    assert response.status_code == 401
