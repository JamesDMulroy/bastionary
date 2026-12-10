import pytest
import json
import requests

def create_logout_request(
    user_id: int,
    timestamp: int
) -> dict:
    return {
        'type': 'logout',
        'user_id': user_id,
        'timestamp': timestamp
    }

def test_single_logout_success():
    logout_request = create_logout_request(1, 1643723400)
    logout_request_json = json.dumps(logout_request)
    response = requests.post('http://example.com/logout', data=logout_request_json)
    assert response.status_code == 200

def test_single_logout_failure():
    logout_request = create_logout_request(1, 1643723400)
    logout_request_json = json.dumps(logout_request)
    response = requests.post('http://example.com/logout', data=logout_request_json, timeout=0.0001)
    assert response.status_code == requests.Timeout
    assert response.headers['Content-Type'] == 'text/html; charset=utf-8'
