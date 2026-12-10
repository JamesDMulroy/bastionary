import pytest
import numpy as np
import requests
from fastapi import FastAPI
from tests.conftest import api_client
from app.routers import oauth_evidence

# happy path test
def test_happy_path_get():
    # set up test client and app
    client = api_client.get_test_client()
    app = FastAPI()
    app.add_api(oauth_evidence)
    # make a get request
    response = client.get('/api/oauth-evidence/status')
    # assert status code and response content
    assert response.status_code == 200
    assert response.json() == {'status': 'success'}

# failure path test
def test_failure_path_get_nonexistent_path():
    # set up test client and app
    client = api_client.get_test_client()
    app = FastAPI()
    app.add_api(oauth_evidence)
    # make a get request to a non-existent path
    response = client.get('/api/oauth-evidence/non-existent-path')
    # assert status code
    assert response.status_code == 404
