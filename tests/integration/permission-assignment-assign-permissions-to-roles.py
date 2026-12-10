# -*- coding: utf-8 -*-
import pytest
import bastion
import bastion.role
from bastion.role import Role
from bastion.permission import Permission

def test_permission_assignment_happy_path():
    # Given
    app = bastion.App()
    role1 = Role('admin')
    role2 = Role('user')
    permission1 = Permission('read')
    permission2 = Permission('write')

    # When
    app.assign_permission_to_role(role1, permission1)
    app.assign_permission_to_role(role2, permission2)

    # Then
    assert app.has_permission(role1, permission1)
    assert not app.has_permission(role2, permission1)
    assert app.has_permission(role2, permission2)

    app.remove_permission_from_role(role1, permission1)
    assert not app.has_permission(role1, permission1)

def test_permission_assignment_failure_path():
    # Given
    app = bastion.App()

    # When
    with pytest.raises(bastion.exceptions.RoleNotFound):
        app.assign_permission_to_role(Role('admin'), Permission('read'))
        app.assign_permission_to_role(Role('non-existent'), Permission('write'))

    # Then
    assert not app.has_permission(Role('admin'), Permission('read'))
    assert not app.has_permission(Role('non-existent'), Permission('write'))
