"""entitlements.py """
from typing import List
import os
import json
import logging
import sys

# type: ignore
from entitlements import *
from entitlements import _get_policies_from_config  # type: ignore

# Define constants
TEST_CONFIG = {"entitlements": "test"}
TEST_POLICY = {"name": "test", "description": "test policy"}

# Test happy path
def test_get_policies_from_config():
    policies = _get_policies_from_config(TEST_CONFIG)
    assert len(policies) == 1

# Test edge case: empty config
def test_get_policies_from_config_empty_config():
    policies = _get_policies_from_config({})

# Test edge case: config with invalid policies
def test_get_policies_from_config_invalid_policies():
    invalid_config = {"entitlements": "test", "policies": "invalid"}
    policies = _get_policies_from_config(invalid_config)
    assert len(policies) == 0
