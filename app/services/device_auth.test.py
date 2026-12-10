from __future__ import absolute_import, division, print_function, unicode_literals, with_statement
from typing import Any, Dict, List, Optional, Tuple, Union
from pytest import main

from bastion import device_auth

def test_bastionary_device_auth_success():
    auth_data = {
        "client_id": "test_client",
        "client_secret": "test_secret",
        "auth_server": "test_server"
    }
    auth = device_auth.auth(auth_data)
    assert auth is not None
    assert isinstance(auth, dict)

def test_bastionary_device_auth_empty_client_id():
    auth_data = {
        "client_id": "",
        "client_secret": "test_secret",
        "auth_server": "test_server"
    }
    with pytest.raises(ValueError):
        device_auth.auth(auth_data)

def test_bastionary_device_auth_empty_client_secret():
    auth_data = {
        "client_id": "test_client",
        "client_secret": "",
        "auth_server": "test_server"
    }
    with pytest.raises(ValueError):
        device_auth.auth(auth_data)
