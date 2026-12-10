from __future__ import print_function
import pytest
import logging

# Define a fixture to create a test environment for testing Role Hierarchy.
@pytest.fixture
def test_env(
    app: str, db: str
) -> dict:
    from app import RoleHierarchyService, App
    from test.util import make_test_app
    app = make_test_app(db)
    role_hierarchy = RoleHierarchyService(app)
    return {
        'app': app,
        'role_hierarchy': role_hierarchy
    }

# Define a test to check role inheritance.
def test_role_inheritance(
    test_env: dict, parent_id: int, expected_parents: list
):
    from app import RoleHierarchyService
    role_hierarchy = test_env['role_hierarchy']
    parent_role = role_hierarchy.get_role(parent_id)
    assert parent_role is not None
    assert parent_role.id == parent_id
    assert parent_role.get_parents() == expected_parents

# Define a test to check role hierarchy error.
def test_role_hierarchy_error(
    test_env: dict, parent_id: int
):
    from app import RoleHierarchyService
    role_hierarchy = test_env['role_hierarchy']
    with pytest.raises(
        Exception, # Exception is caught and not raised.
    ):  # RoleHierarchyService should raise an error.
        role_hierarchy.get_role(parent_id)
