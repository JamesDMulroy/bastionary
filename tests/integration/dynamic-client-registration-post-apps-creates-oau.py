from typing import Dict, List

import pytest
import json
import uuid
import time
import logging

from fastapi import FastAPI
from fastapi import status
from fastapi import OAuth2PasswordBearer
from fastapi import Security
from fastapi import Depends
from fastapi import HTTPException

from fastapi.security import OAuth2PasswordBearer
from fastapi.security import oauth2

from fastapi.testclient import TestClient
from fastapi import status
from fastapi import HTTPException

from tests.utils import get_test_config

from app import app
from app.routers.apps import AppRouter
from app.routers.apps import app_registry

def get_client() -> Dict:
    return {
        'client_id': str(uuid.uuid4()),
        'client_secret': str(uuid.uuid4()),
        'client_name': 'test_app',
        'client_type': 'client_type_test',
        'redirect_uri': 'http://example.com/callback',
        'scopes': 'openid profile email'
    }

def test_app_registration_happy_path() -> None:
    client = TestClient(app)
    data = {
        'client_name': 'test_app',
        'client_type': 'client_type_test',
        'redirect_uri': 'http://example.com/callback',
        'scopes': 'openid profile email'
    }
    response = client.post('/apps', data=json.dumps(data))
    assert response.status_code == status.HTTP_201_CREATED

def test_app_registration_fail_no_client_name() -> None:
    client = TestClient(app)
    data = {
        'client_type': 'client_type_test',
        'redirect_uri': 'http://example.com/callback',
        'scopes': 'openid profile email'
    }
    response = client.post('/apps', data=json.dumps(data))
    assert response.status_code == status.HTTP_400_BAD_REQUEST
