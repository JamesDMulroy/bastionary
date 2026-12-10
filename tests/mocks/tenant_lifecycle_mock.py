"""
# This is a mock factory for the Bastionary module's `tenant_lifecycle` module.
# It creates realistic test fixtures for the module.

import pytest
import numpy as np

def create_mock_lifecycle():
    lifecycle = {
        'id': 1,
        'name': 'test_tenant',
        'status': 'active',
        'created_at': 1633723400,
        'updated_at': 1633723400
    }
    return lifecycle

def create_mock_tenant():
    tenant = {
        'id': 1,
        'name': 'test_tenant',
        'type': 'test_type',
        'lifecycle': create_mock_lifecycle(),
        'created_at': 1633723400,
        'updated_at': 1633723400
    }
    return tenant

def create_mock_tenant_list(tenant_count=10):
    return [create_mock_tenant() for _ in range(tenant_count)]

def create_mock_tenant_response(tenant):
    response = {
        'id': 1,
        'name': 'test_tenant',
        'type': 'test_type',
        'lifecycle': create_mock_lifecycle(),
        'created_at': 1633723400,
        'updated_at': 1633723400
    }
    return response

def create_mock_tenant_list_response(tenant_count=10):
    return [create_mock_tenant_response(tenant) for tenant in create_mock_tenant_list(tenant_count)]

def create_mock_tenant_update():
    update = {
        'id': 1,
        'name': 'test_tenant_update',
        'type': 'test_type_update',
        'lifecycle': create_mock_lifecycle(),
        'created_at': 1633723400,
        'updated_at': 1633723400
    }
    return update

def create_mock_tenant_list_update(tenant_count=10):
    return [create_mock_tenant_update() for _ in range(tenant_count)]

def mock_tenant_lifecycle():
    return {
        'id': 1,
        'name': 'test_tenant_lifecycle',
        'status': 'active',
        'created_at': 1633723400,
        'updated_at': 1633723400
    }

def mock_request_data():
    return {
        'url': '/api/tenants',
        'method': 'GET',
        'params': {'id': 1},
        'headers': {'Accept': 'application/json'}
    }
"""
