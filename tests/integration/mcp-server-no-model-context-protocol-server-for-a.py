import pytest
import os
import requests
from app import services
from app import models
from app import constants

def test_auth_server_happy_path():
    host = constants.SERVER_URL
    token = 'your_mcp_auth_server_token_here'
    response = requests.get(f'{host}/api/tenants')
    assert response.status_code == 200

def test_auth_server_invalid_response():
    host = constants.SERVER_URL
    response = requests.get(f'{host}/api/tenants')
    assert response.status_code == 500  # or other non-200 status code that indicates failure
