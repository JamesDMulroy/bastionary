#!/usr/bin/env 
import pytest
import services.auth
from unittest.mock import patch
from services.auth import auth_client

def test_auth():
    # happy path
    auth_token = auth_client.auth()
    assert auth_token == 'auth_token'

def test_auth_failure():
    # failure path
    auth_client.auth.side_effect = [Exception('test failure')]
    with pytest.raises(Exception):
        auth_client.auth()
