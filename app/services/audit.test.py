# -*- coding: utf-8 -*-

import pytest
from __future__ import print_function
from bastion import audit

def test_audit_happy_path():
    result = audit.audit("hello", "world")
    assert result == "hello world"

def test_audit_empty_string():
    result = audit.audit("", "world")
    assert result == " world"

def test_audit_none_string():
    result = audit.audit(None, "world")
    assert result == " world"
