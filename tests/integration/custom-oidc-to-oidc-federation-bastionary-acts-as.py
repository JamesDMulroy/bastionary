import pytest
from unittest import mock
from fastapi import FastAPI, Depends
from fastapi import HTTPException
from fastapi.test.client import TestClient
from fastapi.test.conftest import Client
from fastapi import security
import requests

def test_custom_oidc_to_oidc_happy_path():
    app = FastAPI()

    # Mock upstream IdP
    upstream_idp = mock.Mock()
    upstream_idp.config = {
        'client_id': 'upstream_client_id',
        'client_secret': 'upstream_client_secret',
        'auth0_domain': 'https://upstream.auth0.com'
    }
    upstream_idp.get_authorize_url = mock.MagicMock(return_value='mocked_url')
    upstream_idp.get_token = mock.MagicMock(return_value='mocked_token')

    # Create test client
    client = TestClient(app)

    # Mock enterprise connection
    enterprise_connection = mock.Mock()
    enterprise_connection.config = {
        'client_id': 'enterprise_client_id',
        'client_secret': 'enterprise_client_secret',
        'oidc_endpoint': 'https://enterprise.idp.com/authorize'
    }
    enterprise_connection.get_authorize_url = mock.MagicMock(return_value='mocked_url')
    enterprise_connection.get_token = mock.MagicMock(return_value='mocked_token')

    # Create test client with custom OIDC IdP
    custom_idp = security.OIDCIdP(upstream_idp)
    test_client = TestClient(app, custom_idp)

    # Test happy-path
    auth_response = test_client.get('/authorize')
    assert auth_response.status_code == 200
    assert auth_response.json()['access_token'] == 'mocked_token'

def test_custom_oidc_to_oidc_failure_path():
    app = FastAPI()

    # Mock upstream IdP with invalid configuration
    upstream_idp = mock.Mock()
    upstream_idp.config = {
        'client_id': 'upstream_client_id',
        'client_secret': 'upstream_client_secret',
        'auth0_domain': ''
    }
    upstream_idp.get_authorize_url = mock.MagicMock(return_value='mocked_url')
    upstream_idp.get_token = mock.MagicMock(return_value='mocked_token')

    # Create test client
    client = TestClient(app)

    # Mock enterprise connection
    enterprise_connection = mock.Mock()
    enterprise_connection.config = {
        'client_id': 'enterprise_client_id',
        'client_secret': 'enterprise_client_secret',
        'oidc_endpoint': 'https://enterprise.idp.com/authorize'
    }
    enterprise_connection.get_authorize_url = mock.MagicMock(return_value='mocked_url')
    enterprise_connection.get_token = mock.MagicMock(return_value='mocked_token')

    # Create test client with custom OIDC IdP
    custom_idp = security.OIDCIdP(upstream_idp)
    test_client = TestClient(app, custom_idp)

    # Test failure-path
    auth_response = test_client.get('/authorize')
    assert auth_response.status_code == 502
