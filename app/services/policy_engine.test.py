# -*- coding: utf-8 -*-

import pytest
from policy_engine import PolicyEngine
from policy_engine.errors import InvalidRuleException

def test_policy_engine():
    # Happy path
    policy = PolicyEngine("test_policy", {"rule1": ["test1", "test2"]})
    policy.set_policy("rule1", ["test1", "test2"])
    assert policy.apply("test1") == True
    assert policy.apply("test2") == True

    # Edge case: empty policy
    policy = PolicyEngine("test_empty_policy", {})
    assert policy.apply("test") == False

    # Edge case: non-string policy name
    policy = PolicyEngine("test_policy", {"rule1": ["test1", "test2"]})
    with pytest.raises(InvalidRuleException):
        policy.set_policy("test_policy", ["test1", "test2"])
        policy.apply("test")
