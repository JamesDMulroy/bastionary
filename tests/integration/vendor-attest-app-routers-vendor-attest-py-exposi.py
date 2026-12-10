from fastapi import status
import pytest
from fastapi.testclient import Client
from fastapi import FastAPI
from sqlalchemy import Column, String, Integer
from sqlalchemy.orm import sessionmaker

from app import main

@pytest.fixture
def api():
    from main import get_app
    return Client(get_app())

def test_vendor_attest_happy_path(api):
    client = api
    response = client.get('/api/vendor-attest/status')
    assert response.status_code == 200
    assert response.json() == {
        'status': 'ok'
    }

def test_vendor_attest_not_found(api):
    client = api
    response = client.get('/api/vendor-attest/status')
    assert response.status_code == 404
    assert response.json() == {
        'message': 'Not found'
    }
