# test_group_to_role.py
import pytest
from app.services.auth import GroupRoleMap
from app.services.auth import get_bastionary_role_sync

def test_group_to_role_map_success():
    role = get_bastionary_role_sync('test-group')
    assert role == 'test-role'

def test_group_to_role_map_failure():
    with pytest.raises(Exception):
        get_bastionary_role_sync('non-existent-group')
