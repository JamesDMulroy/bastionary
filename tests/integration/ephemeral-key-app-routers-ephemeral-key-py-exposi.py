# pytest -s

import os
import requests
from fastapi import FastAPI
from fastapi import HTTPException
from app.main import init_app, get_app

def test_status():
    # Create a test app
    test_app = FastAPI()
    init_app(test_app)
    test_app.mount('/api/ephemeral-key/status', get_app())
    test_app.add_cors_middleware()
    test_app.run_on_fork = True

    # Test the happy path
    response = requests.get('http://127.0.0.1:9000/api/ephemeral-key/status')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}

    # Test the failure path
    response = requests.post('http://127.0.0.1:9000/api/ephemeral-key/status', headers={'Content-Type': 'application/json', 'Authorization': ''})
    assert response.status_code == 401

    # Tear down the test app
    test_app.close()

def test_status_denies_non_authenticated_access():
    # Create a test app
    test_app = FastAPI()
    init_app(test_app)
    test_app.mount('/api/ephemeral-key/status', get_app())
    test_app.add_cors_middleware()
    test_app.run_on_fork = True

    # Test the failure path
    response = requests.get('http://127.0.0.1:9000/api/ephemeral-key/status')
    assert response.status_code == 401

    # Tear down the test app
    test_app.close()
