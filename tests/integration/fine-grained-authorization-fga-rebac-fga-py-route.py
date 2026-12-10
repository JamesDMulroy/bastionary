import pytest

from app.definitions import get_user, get_role, get_object

def test_fga_get_authorization_happy_path():
    user = get_user("Alice", "admin", ["edit_post", "delete_post"])
    role = get_role("admin")
    assert get_object("post", "create", user, role)

def test_fga_get_authorization_failure_path():
    user = get_user("Alice", "member", [])
    role = get_role("admin")
    assert not get_object("post", "create", user, role)
