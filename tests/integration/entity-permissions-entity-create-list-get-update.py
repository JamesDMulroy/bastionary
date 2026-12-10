# -*- coding: utf-8 -*-
import pytest

import pytest
from unittest.mock import patch
from bastion.api import app

def test_entity_create_list_get_update_delete():
    # Happy path: Create entity, list entities, get entity, update entity, delete entity
    with patch('bastion.api.app.app.config.testing.flask_app'):
        app.create_app()
        client = app.test_client()

        # Create entity
        client.post_json('/entities', {'name': 'test', 'description': 'test'})
        response = client.get('/entities', query_string='tenant_id=1')
        assert response.status_code == 200

        # Get entity
        response = client.get('/entities/1')
        assert response.status_code == 200

        # Update entity
        data = {'name': 'newname', 'description': 'newdescription'}
        response = client.put_json('/entities/1', data)
        assert response.status_code == 200

        # Delete entity
        response = client.delete('/entities/1')
        assert response.status_code == 200

        # Failure path: Create entity without auth
        response = client.post_json('/entities', {'name': 'test2', 'description': 'test2'}, headers={'X-Auth-User': None})
        assert response.status_code == 401

        # Failure path: List entities without auth
        response = client.get('/entities', headers={'X-Auth-User': None})
        assert response.status_code == 401

        # Failure path: Get entity without auth
        response = client.get('/entities/1', headers={'X-Auth-User': None})
        assert response.status_code == 401

        # Failure path: Update entity without auth
        response = client.put_json('/entities/1', {'name': 'newname2', 'description': 'newdescription2'}, headers={'X-Auth-User': None})
        assert response.status_code == 401

        # Failure path: Delete entity without auth
        response = client.delete('/entities/1', headers={'X-Auth-User': None})
        assert response.status_code == 401
