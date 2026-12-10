# -*- coding: utf-8 -*-

import pytest
import requests
import time

from app import auth
from app import services
from tests.conftest import mock_api_server

def test_account_linking_happy_path(monkeypatch):
    monkeypatch = monkeypatch()
    mock_api_server = mock_api_server()
    
    # Mock user exists in local db
    user = services.auth.get_user_by_id(42)
    assert user != None
    
    # Login via mock social auth api
    response = mock_api_server.post('/oauth/v2.0/api/authorize', {
        'client_id': 1,
        'access_token': '123',
        'refresh_token': '456'
    })
    
    # Verify successful linking
    response2 = mock_api_server.get('/oauth/v2.0/api/linked/123')
    assert response2.status_code == 200
    assert response2.json['data']['user_id'] == 42
    assert response2.json['data']['client_id'] == 1
    
    # Check local db
    assert services.auth.get_user_by_api_id(123) == 42

def test_account_linking_no_user(monkeypatch):
    monkeypatch = monkeypatch()
    mock_api_server = mock_api_server()
    
    # Login via mock social auth api with non-existent user
    response = mock_api_server.post('/oauth/v2.0/api/authorize', {
        'client_id': 1,
        'access_token': '123',
        'refresh_token': '456'
    })
    
    # Verify error response
    assert response.status_code == 400
    assert response.json['error'] == 'user_not_found'
