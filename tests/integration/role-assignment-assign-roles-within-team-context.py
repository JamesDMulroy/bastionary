import unittest
import os
import pytest
from unittest.mock import patch
from unittest.mock import call
from enterprise_connections import get_user_role

class TestEnterpriseConnections:
    def test_get_user_role_happy_path(self):
        user = 'john'
        role = 'admin'
        expected_role = (user, role)
        with patch('enterprise_connections.role_mapping') as mock_role_mapping:
            mock_role_mapping.return_value = {user: role}
            result = get_user_role(user)
            assert result == expected_role

    def test_get_user_role_failure_path(self):
        user = 'john'
        with patch('enterprise_connections.role_mapping') as mock_role_mapping:
            with self.assertRaises(KeyError):
                get_user_role(user)

def pytest_add_finalizer(request):
    if request.node.name == 'test_get_user_role_happy_path':
        with open('role_mapping.json', 'w') as file:
            file.write('{ "john": "admin" }')

def pytest_runtest_maketestitem(item, name):
    if item.name.startswith('test_'):
        return super().pytest_runtest_maketestitem(item, name)
