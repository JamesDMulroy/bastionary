# -*- coding: utf-8 -*-
import os
import pytest
from bastion import mfa

def test_mfa_login_flow_happy_path():
    # Set up test environment
    mfa_token = mfa.login_flow('username', 'password')
    assert mfa_token is not None

def test_mfa_login_flow_failure_path():
    # Set up test environment
    with pytest.raises(ValueError):
        mfa.login_flow('invalid_username', 'invalid_password')
