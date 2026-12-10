import pytest

import bastion.api
from bastion.api import app

def test_user_profiles_happy_path():
    with bastion.api.test_client() as client:
        response = client.get('/api/v1/metadata')
        assert response.status_code == 200

        user = {
            'name': 'Alice',
            'avatar': 'https://example.com/alice.jpg',
            'metadata': {'key1': 'value1', 'key2': 'value2'}
        }
        response = client.post('/api/v1/profiles', data={'user': user})
        assert response.status_code == 201

        response = client.get('/api/v1/profiles')
        assert response.status_code == 200

        user_id = response.json['id']
        response = client.get(f'/api/v1/profiles/{user_id}')
        assert response.status_code == 200

        response = client.put(f'/api/v1/profiles/{user_id}', data={'user': user})
        assert response.status_code == 200

        response = client.delete(f'/api/v1/profiles/{user_id}')
        assert response.status_code == 204

def test_user_profiles_no_profiles():
    with bastion.api.test_client() as client:
        response = client.get('/api/v1/profiles')
        assert response.status_code == 200

        assert response.json == []

def test_user_profile_metadata():
    with bastion.api.test_client() as client:
        user = {
            'metadata': {'key1': 'value1', 'key2': 'value2'}
        }
        response = client.post('/api/v1/profiles', data={'user': user})
        assert response.status_code == 201

        user_id = response.json['id']
        response = client.get(f'/api/v1/profiles/{user_id}')
        assert response.status_code == 200

        response = client.patch(f'/api/v1/profiles/{user_id}', data={'metadata': {'key3': 'value3'}})
        assert response.status_code == 200

        response = client.get(f'/api/v1/profiles/{user_id}')
        assert response.status_code == 200

        assert response.json['metadata']['key3'] == 'value3'
