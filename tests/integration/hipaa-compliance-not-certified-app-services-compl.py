# -*- coding: utf8
import os
import re
import pytest

def test_compliance_happy_path():
    # happy path: compliance is enabled and everything works as expected
    assert os.path.exists('/path/to/secret/data.txt') == False

def test_compliance_failure_path():
    # failure path: compliance is disabled
    assert os.path.exists('/path/to/secret/data.txt') == True
