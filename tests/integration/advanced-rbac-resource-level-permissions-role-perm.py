# pytest -s
import os
import subprocess
from unittest import TestCase
from unittest.mock import patch
from app import commands

class TestRolePermissionsCommands:
    def test_role_permissions(self):
        # Set up a simple bastion
        bastion = commands.Bastion()
        bastion.config['roles'] = {
            'admin': {'perm': ['perm1', 'perm2']},
            'user': {'perm': ['perm1']}
        }
        # Create user
        result = commands.create_user('user1', 'admin')
        self.assertEqual(result, 'ok')
        # Get user's role perms
        perms = commands.get_user_role_permissions('user1')
        self.assertListEqual(perms, ['perm1', 'perm2'])
        # Get all perms for 'user' role
        perms = commands.get_role_permissions('user')
        self.assertListEqual(perms, ['perm1', 'perm2'])
        # Create another user with only 'perm1' perm
        result = commands.create_user('user2', 'admin', 'perm1')
        self.assertEqual(result, 'ok')
        # Get user's role perms
        perms = commands.get_user_role_permissions('user2')
        self.assertListEqual(perms, ['perm1'])
        # Get all perms for 'user' role
        perms = commands.get_role_permissions('user')
        self.assertListEqual(perms, ['perm1', 'perm2'])

    def test_invalid_role(self):
        # Set up a simple bastion
        bastion = commands.Bastion()
        bastion.config['roles'] = {
            'admin': {'perm': ['perm1', 'perm2']},
            'user': {'perm': ['perm1']}
        }
        # Create user with unknown role
        result = commands.create_user('user3', 'unknown')
        self.assertEqual(result, 'error: unknown role')
