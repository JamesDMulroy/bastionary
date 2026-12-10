"""
tests/integration/test_apple_auth.py

"""
import pytest
import requests
import json
from services.social_auth import get_apple_auth_url, apple_callback, _build_apple_client_secret
from fastapi import FastAPI, FastAPI

app = FastAPI()

@app.on_event("pytest")
def test_apple_auth_success():
    # Happy path test for Apple OAuth
    client_id = 'your_apple_app_client_id'
    client_secret = 'your_apple_app_client_secret'
    redirect_uri = 'http://localhost:8000/apple/callback'
    auth_url = get_apple_auth_url(client_id, client_secret, redirect_uri)
    response = requests.post(auth_url, headers={'Content-Type': 'application/x-www-form-urlencoded'})
    assert response.status_code == 200

    # First-consent user payload
    user_payload = {
        'name': 'Jane Doe',
        'locale': 'en',
        'country_code': 'US'
    }
    user_json = json.dumps(user_payload, separators=(',', ''))
    headers = {
        'Authorization': 'Bearer eyJd2p3bGK0b... (truncated)',
        'Content-Type': 'application/json'
    }
    response = requests.post('http://localhost:8000/apple/callback', headers=headers, data=user_json)
    assert response.status_code == 200

    # Failure path test for Apple OAuth
    bad_client_id = 'bad_client_id'
    bad_auth_url = get_apple_auth_url(bad_client_id, client_secret, redirect_uri)
    response = requests.post(bad_auth_url, headers={'Content-Type': 'application/x-www-form-urlencoded'})
    assert response.status_code == 401
