# -*- coding: utf-8 -*-
# tests/commands/definitions_test.py

import re
from app.commands.definitions import PasswordPolicy

def test_password_policy_happy_path():
    policy = PasswordPolicy()
    policy.length = 8
    policy.complexity = True
    policy.min_uppercase = True
    policy.min_digit = True
    policy.min_special_char = True
    policy.min_alphanumeric = True
    policy.min_symbol = True
    policy.max_length = 16
    assert policy.validate('PasswordPolicyHAppyPaTh') == True

def test_password_policy_failing_path():
    policy = PasswordPolicy()
    policy.length = 7
    policy.complexity = True
    policy.min_uppercase = True
    policy.min_digit = True
    policy.min_special_char = True
    policy.min_alphanumeric = True
    policy.min_symbol = True
    policy.max_length = 16
    assert policy.validate('short') == False
