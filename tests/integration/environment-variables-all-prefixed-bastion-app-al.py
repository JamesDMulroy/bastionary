from __future__ import absolute_import, division, print_function, unicode_literals
import pytest
from typing import Dict
from bastion import settings
import os

def test_env_variables():
    # Test that we get the correct value for a BASTION variable
    assert settings.BASTION_TEST_VAR == 'hello'
    # Test that we get the correct default value for a non-existent BASTION variable
    assert settings.BASTION_TEST_VAR_2 == 'default_value'

def test_env_variables_not_set_fails():
    # Test that we fail when trying to get a non-existent BASTION variable
    with pytest.raises(KeyError):
        settings.BASTION_TEST_VAR_3
