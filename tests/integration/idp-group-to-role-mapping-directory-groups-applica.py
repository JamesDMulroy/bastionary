import pytest

from app import oidc

def test_oidc_group_to_role_happy():
    config = {
        "groups": {
            "group1": "role1",
            "group2": "role2"
        }
    }
    result = oidc.group_to_role(config, "group1")
    assert result == "role1"

def test_oidc_group_to_role_none():
    config = {
        "groups": {
            "group1": "role1"
        }
    }
    result = oidc.group_to_role(config, "group2")
    assert result is None
