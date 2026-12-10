#!/usr/bin/python

import unittest
from bastion.commands import commands

class TestSuperadminBypass:
    def test_superadmin_bypass_happy_path(self):
        # Create a test user with superadmin privileges
        from bastion import models  # NOQA: D010
        from bastion import db  # NOQA: D010

        user = models.User(
            name='Superadmin',
            is_superuser=True
        )
        db.session.add(user)
        db.session.commit()

        # Create a test command that checks for permission
        class TestCommand(commands.Command):
            def execute(self, app, context):
                return 0

        # Try to run the command as superadmin
        context = commands.Context(user=user, args={})
        result = commands.execute(app, context)
        assert result == 0

    def test_superadmin_bypass_failure_path(self):
        # Create a test user without superadmin privileges
        user = models.User(
            name='Nonadmin',
            is_superuser=False
        )
        db.session.add(user)
        db.session.commit()

        # Try to run the command without superadmin privileges
        class TestCommand(commands.Command):
            def execute(self, app, context):
                return -1

        context = commands.Context(user=user, args={})
        result = commands.execute(app, context)
        assert result != 0

    def test_superadmin_bypass_no_user(self):
        # Try to run the command without a user
        class TestCommand(commands.Command):
            def execute(self, app, context):
                return 0

        context = commands.Context(user=None, args={})
        result = commands.execute(app, context)
        assert result == -1

        # Try to run the command with a non-existent user
        user = None
        context = commands.Context(user=user, args={})
        result = commands.execute(app, context)
        assert result == -1
