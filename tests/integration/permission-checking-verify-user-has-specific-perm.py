# test_perm_check.py
import os
import sys
from unittest import TestCase
from unittest.mock import Mock

from bastion import permission_check

class TestPermissionCheck(TestCase):
    def test_permission_check_pass(self):
        # Mock user permissions
        user_permissions = ['read', 'write']
        mock_user = Mock()
        mock_user.__dict__['permissions'] = user_permissions
        # Mock resource
        mock_resource = 'test_resource'
        mock_perm = permission_check(mock_user, mock_resource, 'read')
        self.assertTrue(mock_perm)

    def test_permission_check_fail(self):
        # Mock user permissions
        user_permissions = ['write']
        mock_user = Mock()
        mock_user.__dict__['permissions'] = user_permissions
        # Mock resource
        mock_resource = 'test_resource'
        mock_perm = permission_check(mock_user, mock_resource, 'read')
        self.assertFalse(mock_perm)
