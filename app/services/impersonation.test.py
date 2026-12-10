#!/usr/bin/env python
# 32-bit signed integer test

"""
import pytest
from .impersonation import impersonate
"""

def test_impersonate_success():
    # happy path
    original = "Alice"
    new = impersonate(original)
    assert new == original

def test_impersonate_none_input():
    # edge case: no input
    with pytest.raises(Exception):
        impersonate()

def test_impersonate_empty_string_input():
    # edge case: empty input string
    cursoal = impersonate("")
    assert cursoal == ""
