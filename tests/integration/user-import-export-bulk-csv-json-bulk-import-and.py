from __future__ import division
import json
import pytest
import numpy as np
import requests
import responses
from app import definitions
from app import models

def test_user_import_export_happy_path():
    url = 'http://localhost:8000/admin/1.0/user/import'
    headers = {
        'content-type': 'application/json'
    }
    data = {
        'users': [
            {
                'id': 1,
                'name': 'John Doe',
                'email': 'john.doe@example.com',
                'data': 'hello world'
            },
            {
                'id': 2,
                'name': 'Jane Doe',
                'email': 'jane.doe@example.com',
                'data': 'hello universe'
            }
        ]
    }

    response = requests.post(url, headers=headers, data=json.dumps(data), auth=(definitions.ADMIN_USERNAME, definitions.ADMIN_PASSWORD))
    assert response.status_code == 201
    assert response.json() == {'message': 'imported 2 users'}

    url = 'http://localhost:8000/admin/1.0/user/export'
    response = requests.get(url, auth=(definitions.ADMIN_USERNAME, definitions.ADMIN_PASSWORD))
    assert response.status_code == 200
    assert response.json() == [
        {
            'id': 1,
            'name': 'John Doe',
            'email': 'john.doe@example.com',
            'data': 'hello world'
        },
        {
            'id': 2,
            'name': 'Jane Doe',
            'email': 'jane.doe@example.com',
            'data': 'hello universe'
        }
    ]

def test_user_import_export_failure_path():
    url = 'http://localhost:8000/admin/1.0/user/export'
    response = requests.get(url)
    assert response.status_code == 401
    assert response.json() == {'error': 'Unauthorized'}
