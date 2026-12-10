"""
# -*- coding: utf-8 -*-

import pytest
import pytest_mock
import json
import os

# fixture
@pytest.fixture
def client():
    from fastapi import FastAPI
    import uvicorn
    from app curso.main import create_app
    from app.routers import jwt_blocklist

    app = create_app({'testing': True})
    return app

@pytest.fixture
def client_undeployed():
    from fastapi import FastAPI
    from app.curso.main import create_app
    from app.routers import jwt_blocklist

    app = create_app({'testing': True, 'deployed': False})
    return app

# tests
def test_get_status(client):
    from fastapi import Request
    from fastapi import HTTPException
    from tests.utils import api_request
    from tests.utils import assert_status

    response = api_request(client, 'GET', '/api/jwt-blocklist/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_get_status_undeployed(client_undeployed):
    from fastapi import Request
    from fastapi import HTTPException
    from tests.utils import api_request
    from tests.utils import assert_status

    with pytest.raises(HTTPException):
        api_request(client_undeployed, 'GET', '/api/jwt-blocklist/status')
"""
