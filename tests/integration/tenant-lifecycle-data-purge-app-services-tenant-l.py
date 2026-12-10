#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import absolute_import
from datetime import datetime
from freezegun import freeze
from pytest import main
from app.routers.tenant_lifecycle import TenantLifecycleRouter
from app.services.tenant_lifecycle import TenantLifecycle

def test_tenant_lifecycle_happy_path(freezegun):
    # Set-up data
    tenant = TenantLifecycle.create({'name': 'test_tenant'})
    assert tenant.get_id()
    assert tenant.is_active()

    # Soft delete
    tenant.soft_delete()
    assert tenant.is_soft_deleted()
    assert tenant.is_expired(30)

    # Reactivate
    assert tenant.reactivate()
    assert not tenant.is_expired()

    # Hard purge
    assert tenant.hard_purge()
    assert not tenant.is_active()

    # Export
    export = tenant.export_bundle()
    assert export == {'name': 'test_tenant'}

    # Sweep
    tenants = TenantLifecycle.sweep_due_purges()
    assert tenants == [{'name': 'test_tenant', 'id': '123'}]

def test_tenant_lifecycle_error_path(freezegun):
    # Set-up data
    tenant = TenantLifecycle.create({'name': 'error_tenant'})
    with pytest.raises(Exception):
        tenant.hard_purge()

def test_tenant_lifecycle_router():
    # Create a client
    client = Client()

    # Test DELETE /tenants/{id}
    response = client.delete('/tenants/123')
    assert response.status_code == 204

    # Test /reactivate
    response = client.post('/tenants/123/reactivate')
    assert response.status_code == 200

    # Test /purge
    response = client.post('/tenants/123/purge')
    assert response.status_code == 200

    # Test /export
    response = client.get('/tenants/123/export')
    assert response.status_code == 200

    # Test /exports/{id}
    response = client.get('/tenants/123/export/1')
    assert response.status_code == 200

    # Test /sweep
    response = client.get('/sweep')
    assert response.status_code == 200
