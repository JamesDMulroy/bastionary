from __future__ import absolute_import
import sys
import pytest

from sso_enforcement import sso_enforcer

def test_sso_enforcer_happy():
    enforcer = sso_enforcer.SSOEnforcer()
    enforcer.enforce('username')
    enforcer.enforce('username')
    assert enforcer.count == 2

def test_sso_enforcer_empty_input():
    with pytest.raises(ValueError):
        enforcer = sso_enforcer.SSOEnforcer()
        enforcer.enforce('')

def test_sso_enforcer_non_string_input():
    with pytest.raises(ValueError):
        enforcer = sso_enforcer.SSOEnforcer()
        enforcer.enforce(1)
