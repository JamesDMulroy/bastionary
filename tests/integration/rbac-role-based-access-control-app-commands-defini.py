"""Integration test for RBAC definitions."""

import pytest

def test_rbac_definitions_happy_path():
    from app.commands.definitions import RBACDefinition

    # Create a new definition
    rbac_definition = RBACDefinition(name="my-definition", roles=["role1", "role2"])

    # Get a definition by name
    definition = RBACDefinition.get_definition_by_name("my-definition")

    # Check that the definition was created correctly
    assert definition.name == "my-definition"
    assert definition.roles == ["role1", "role2"]

def test_rbac_definitions_failure_path():
    from app.commands.definitions import RBACDefinition

    # Try to get a non-existent definition
    with pytest.raises(RBACDefinition.DefinitionNotFoundError):
        RBACDefinition.get_definition_by_name("non-existent-definition")
