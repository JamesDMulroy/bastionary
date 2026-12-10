# -*- coding: utf-8 -*-
import pytest
from bastion import util

def test_config_get():
    # test with valid config key
    assert util.config_get("foo") == "bar"

def test_config_get_superadmin_gate_denied():
    # test config_get with superadmin gated key when not a superadmin
    with pytest.raises(EnvironmentError):
        util.config_get("superadmin_gate_denied", superadmin=False)
