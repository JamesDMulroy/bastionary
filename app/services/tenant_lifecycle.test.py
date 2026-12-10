from __future__ import division
from __future__ import absolute_import
from __future__ import print_function
import os
import pytest
from . import tenant_lifecycle
import datetime
import json
from unittest import mock
from . import helpers

class TestTenantLifecycle:
    def test_normal_lifecycle(self):
        tenant = {"id": 1, "name": "my_tenant"}
        lifecycle_result = tenant_lifecycle(tenant)
        assert lifecycle_result == "success"

    def test_lifecycle_with_invalid_data(self):
        with pytest.raises(Exception):
            tenant_lifecycle({"id": None, "name": "my_tenant"})

    def test_lifecycle_with_no_data(self):
        with pytest.raises(Exception):
            tenant_lifecycle({})
