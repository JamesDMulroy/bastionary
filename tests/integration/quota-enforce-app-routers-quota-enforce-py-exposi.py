import requests
import os
import json

def test_quota_enforce_get_status_success():
    url = 'http://localhost:8000/api/quota-enforce/status'
    response = requests.get(url)
    assert response.status_code == 200
    assert response.json()['available'] == 1000

def test_quota_enforce_get_status_no_data():
    url = 'http://localhost:8000/api/quota-enforce/status'
    response = requests.get(url)
    assert response.status_code == 500
    assert 'error' in response.json()
