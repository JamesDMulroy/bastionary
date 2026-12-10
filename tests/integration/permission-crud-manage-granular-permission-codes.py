import pytest
from bastion import models, permissions

def test_create_and_delete():
    # Arrange
    p1 = "code1"
    p2 = "code2"

    # Act
    permissions.create(p1)
    permissions.delete(p1)

    # Assert
    assert permissions.exists(p1) == False

def test_delete_non_existent_permission():
    # Arrange
    p = "code1"

    # Act
    with pytest.raises(permissions.PermissionNotFound):
        permissions.delete(p)

    # Assert
    assert permissions.exists(p) == False
