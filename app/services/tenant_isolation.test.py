from __future__ import absolute_import, division, print_function, unicode_literals
from typing import Any, Dict, Optional
import unittest
from bastion import tenant_isolation

class TestTenantIsolation:
    def test_tenant_isolation_happy_path(self):
        # Arrange
        tenant_isolation = tenant_isolation.TenantIsolation()
        tenant_id = "tenant_id"

        # Act
        result = tenant_isolation.isolate_tenant(tenant_id)

        # Assert
        assert result == tenant_id

    def test_tenant_isolation_none_tenant_id(self):
        # Arrange
        tenant_isolation = tenant_isolation.TenantIsolation()

        # Act
        result = tenant_isolation.isolate_tenant(None)

        # Assert
        assert result == "UnknownTenant"
