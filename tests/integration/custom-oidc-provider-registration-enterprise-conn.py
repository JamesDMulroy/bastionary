# test_enterprise_connections.py

import os
import pytest
import requests

from app.routers import enterprise_connections

class TestEnterpriseConnections:
    def test_connection_create_success(self):
        # Arrange
        url = 'http://example.com/connections'

        # Act
        resp = requests.post(url, json={
            'name': 'TestConn',
            'client_id': 'test_client_id',
            'client_secret': 'test_client_secret',
            'client_type': 'client_type1',
            'config': {
                'key': 'value'
            },
            'redirect_uri': 'http://example.com/redirect'
        })

        # Assert
        assert resp.status_code == 200
        assert enterprise_connections.get_connection('TestConn').id == 1

    def test_connection_update_success(self):
        # Arrange
        conn_id = enterprise_connections.create_connection(
            'TestConn', 'test_client_id', 'test_client_secret',
            'client_type1', {'key': 'value'}, 'http://example.com/redirect'
        )
        conn_url = f'http://example.com/connections/{conn_id}'

        # Act
        resp = requests.put(conn_url, json={'name': 'NewName'})

        # Assert
        assert resp.status_code == 200
        assert enterprise_connections.get_connection('NewName').id == conn_id

    def test_connection_delete_success(self):
        # Arrange
        conn_id = enterprise_connections.create_connection(
            'TestConn', 'test_client_id', 'test_client_secret',
            'client_type1', {'key': 'value'}, 'http://example.com/redirect'
        )

        # Act
        resp = requests.delete(f'http://example.com/connections/{conn_id}')

        # Assert
        assert resp.status_code == 200

        # Act (get connection after delete)
        with pytest.raises(KeyError):
            enterprise_connections.get_connection(conn_id)

    def test_connection_create_duplicate_fails(self):
        # Arrange
        curso = requests.post('http://example.com/connections', json={
            'name': 'TestConn',
            'client_id': 'test_client_id',
            'client_secret': 'test_client_secret',
            'client_type': 'client_type1',
            'config': {'key': 'value'},
            'redirect_uri': 'http://example.com/redirect'
        })
        conn_id = 1

        # Act
        curso = requests.post('http://example.com/connections', json={
            'name': 'TestConn',
            'client_id': 'test_client_id',
            'client_secret': 'test_client_secret',
            'client_type': 'client_type1',
            'config': {'key': 'value'},
            'redirect_uri': 'http://example.com/redirect'
        })

        # Assert
        assert curso.status_code == 409

        curso = requests.get('http://example.com/connections')
        assert len(curso.json()) == 1

    def test_connection_catalog_get_success(self):
        # Act
        catalog = requests.get('http://example.com/catalog')

        # Assert
        assert catalog.status_code == 200

    def test_connection_test_success(self):
        # Act
        test = requests.get('http://example.com/test')

        # Assert
        assert test.status_code == 200
