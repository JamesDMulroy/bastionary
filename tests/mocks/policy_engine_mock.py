from __future__ import print_function

import numpy as np
from scipy import linalg

class Policy:
    def __init__(self, name, params):
        self.name = name
        self.params = params

class PolicySet:
    def __init__(self, name):
        self.name = name

    def add(self, policy):
        self.policies = []
        self.policies.append(policy)

    def get_policies(self):
        return self.policies

factory = PolicySet('default')

def policy_factory(policy_name, params):
    return Policy(policy_name, params)

def policy_set_factory(policy_set_name):
    return PolicySet(policy_set_name)

def get_default_policy_set():
    default_policy_set = policy_set_factory('default')
    default_policy = policy_factory('default', {'a': 1, 'b': 2})
    default_policy_set = policy_set_factory('default')
    default_policy_set.add(default_policy)
    return default_policy_set

def get_multiple_policy_sets():
    default_policy_set = get_default_policy_set()
    other_policy_set = policy_set_factory('other')
    default_policy_set.add(other_policy_set)
    return default_policy_set, other_policy_set

def get_multiple_policies():
    default_policy = policy_factory('default', {'a': 1, 'b': 2})
    other_policy = policy_factory('other', {'c': 3, 'd': 4})
    policy_set = policy_set_factory('default')
    policy_set.add(default_policy)
    policy_set.add(other_policy)
    return policy_set, default_policy, other_policy

def get_nested_policy_set():
    default_policy_set = get_default_policy_set()
    other_policy_set = policy_set_factory('other')
    default_policy_set.add(other_policy_set)
    other_policy_set.add(get_policy_set_factory('nested'))
    return default_policy_set, other_policy_set

def get_nested_policies():
    policy_set = get_multiple_policies()
    default_policy = policy_set.get_policies()[0]
    other_policy = policy_set.get_policies()[1]
    nested_policy_set = get_nested_policy_set()
    policy = nested_policy_set.get_policies()[0].get_policies()[0]
    return policy_set, default_policy, other_policy, policy
