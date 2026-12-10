# -*- coding: utf-8 -*-

import pytest
import requests
from app.routers.jwks_cache import JWKS_CACHE

def test_jwks_cache_happy_path():
    url = 'http://localhost:8000/api/jwks-cache/status'
    response = requests.get(url, headers={'Accept': 'application/json'})
    assert response.status_code == 200

def test_jwks_cache_failure_path():
    url = 'http://localhost:8000/api/jwks-cache/status'
    response = requests.get(url, headers={'Accept': 'application/json'})
    assert response.status_code == 503
