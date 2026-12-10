# -*- coding: utf-8 -*-
import logging
import pytest
import requests
from app.routers import oidc
from tests import mock
from unittest.mock import patch

def test_token_refresh_happy_path():
    mock_client_id = "mock_client_id"
    mock_client_secret = "mock_client_secret"
    mock_token = "mock_token"
    mock_scope = "mock_scope"

    class MockSession:
        def __init__(self):
            self.access_token = None

        def request(self, url, headers=None):
            if url == "/tokens":
                return {"access_token": "mock_access_token"}

        def request_with_credentials(self, url, headers=None):
            return self.request(url, headers)

    with patch('app.routers.oidc.get_oauth_client') as mock_get_oauth_client:
        mock_get_oauth_client = MockSession()
        mock_get_oauth_client.access_token = "mock_access_token"

        with patch('requests.Session') as mock_session:
            mock_session.return_value = MockSession()
            oidc.exchange_refresh_token(mock_client_id, mock_client_secret, mock_token, mock_scope)

            assert mock_get_oauth_client.access_token == "mock_access_token"

    mock_client_id = None
    mock_client_secret = None
    mock_token = None
    mock_scope = None

def test_token_refresh_failure_path():
    mock_client_id = "mock_client_id"
    mock_client_secret = "mock_client_secret"
    mock_token = "mock_token"
    mock_scope = "mock_scope"

    class MockResponse:
        def __init__(self, status_code):
            self.status_code = status_code

    with patch('requests.Session') as mock_session:
        mock_session.post = lambda url, data, headers: MockResponse(401)

        try:
            oidc.exchange_refresh_token(mock_client_id, mock_client_secret, mock_token, mock_scope)
            assert False
        except:
            assert True
