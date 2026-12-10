# tests/test_api_key_auth.py
from typing import List, Dict, Any
import pytest
import requests
from api import api
from api import definitions

@pytest.fixture
def api_client():
    # Create an instance of the API object
    return api.API()

@pytest.fixture
def api_client_with_key(api_client: Any):
    # Create an instance of the API object with a key
    return api.API(key='test_api_key')

def test_api_key_auth_happy_path(api_client: Any):
    # Create an API client with a key
    client = api_client_with_key
    # Set the client's key
    client.key = 'test_api_key'
    # Send a GET request to the server
    response = client.get('http://example.com/api/endpoint')
    # Check that the response status code is 200 (OK)
    assert response.status_code == 200

def test_api_key_auth_failure_path(api_client: Any):
    # Create an API client without a key
    client = api_client
    # Send a GET request to the server
    response = client.get('http://example.com/api/endpoint')
    # Check that the response status code is 401 (Unauthorized)
    assert response.status_code == 401
