# -*- coding: utf-8 -*-
import pytest
from bastion.feature.totp import enable_totp, disable_totp

@pytest.mark.parametrize("test_name, enabled", [
    ("enable", True),
    ("disable", False),
])
def test_totp(test_name, enabled):
    if test_name == "enable":
        enable_totp()
        assert enabled == True
    elif test_name == "disable":
        disable_totp()
        assert enabled == False
    assert enabled == (test_name == "disable")
