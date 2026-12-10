import pytest
import json

def test_guest_token_valid(tmp):
    # happy path: get anon user w/ guest token
    user = 'anonuser123'
    token = 'guest-token'
    expected = json.dumps({'username': 'anonuser123'})
    response = tmp.client.get('/', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    assert response.json == expected

def test_guest_token_invalid(tmp):
    # failure path: missing token
    response = tmp.client.get('/')
    assert response.status_code == 401
    assert response.json == {'error': 'Unauthorized: no auth token'}
