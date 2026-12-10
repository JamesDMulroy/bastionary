"""
import pytest
from unittest import mock
from bastion.sso_enforcement import sso_enforcement

def test_sso_enforcement_passes():
    mock_user = {
        "uid": 1,
        "gid": 1
    }
    mock_group = {
        "uid": 1,
        "gid": 1,
        "users": [1]
    }

    with mock.patch('bastion.sso_enforcement.get_user') as mock_get_user:
        mock_get_user = mock_get_user.return.__self__
        mock_get_user.return_value.__getattribute__.return_value = mock_get_user
        result = sso_enforcement.enforce_sso(mock_user, mock_group)
        assert result is True

def test_sso_enforcement_fails_no_user():
    mock_group = {
        "uid": 1,
        "gid": 1,
        "users": []
    }

    with mock.patch('bastion.sso_enforcement.get_user') as mock_get_user:
        result = sso_enforcement.enforce_sso(mock_group, mock_group)
        assert result is False
"""
