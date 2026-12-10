import json
import requests
import pytest

from app.routers.auth import AuthClient

def test_download_secure_url_success():
    client = AuthClient('localhost:8000')
    response = client.get(
        'api/secure_url/123',
        headers={'Authorization': 'Bearer MY_TOKEN'}
    )
    assert response.status_code == 200

def test_download_secure_url_failure():
    client = AuthClient('localhost:8000')
    response = client.get(
        'api/secure_url/invalid',
        headers={'Authorization': 'Bearer MY_TOKEN'}
    )
    assert response.status_code == 401
