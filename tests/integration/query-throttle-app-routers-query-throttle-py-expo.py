from fastapi import FastAPI
import pytest
import requests

# Setup and teardown
def setup():
    pass

def teardown():
    pass

# Test cases

def test_query_throttle_status():
    # Test case 1: Get throttle status with correct response
    app = FastAPI()
    app.query_throttle = True
    response = requests.get('http://localhost:8000/api/query-throttle/status')
    assert response.status_code == 200
    assert response.json() == {'throttle': True}

def test_query_throttle_status_disabled():
    # Test case 2: Get throttle status with response when throttle is disabled
    app = FastAPI()
    app.query_throttle = False
    response = requests.get('http://localhost:8000/api/query-throttle/status')
    assert response.status_code == 400
    assert response.json() == {'error': 'Query throttle is disabled.'}
