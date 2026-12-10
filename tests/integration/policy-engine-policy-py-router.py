import pytest

import numpy as np

class PolicyEngine:
    def __init__(self):
        self.policy = []

    def add_policy(self, func):
        self.policy.append(func)

    def run_policy(self, inputs):
        for policy in self.policy:
            policy(inputs)

def happy_path():
    policy = PolicyEngine()
    policy.add_policy(lambda x: x > 0)
    policy.add_policy(lambda x: x < 10)
    assert policy.run_policy(5) == (True, True)

def failure_path():
    policy = PolicyEngine()
    policy.add_policy(lambda x: x > 0)
    assert policy.run_policy(-1) == (True, True)

def test_policy_engine():
    happy_path()
    failure_path()
