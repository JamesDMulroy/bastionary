from __future__ import (division, unicode_literals, print_function)
import unittest
from ..password_policy import policy  # noqa: 1.3

class TestPolicy(unittest.TestCase):
    def test_valid(self):
        rule = policy.Ruleset().add_rule(policy.MaxAgeLimit, 5)
        policy_manager = policy.PolicyManager()
        policy_manager.set_rule(rule)
        result = policy_manager.apply('user1', 10)
        self.assertEqual(result, True)
        self.assertEqual(policy_manager.get('user1'), 5)

    def test_zero_max_age(self):
        rule = policy.Ruleset().add_rule(policy.MaxAgeLimit, 0)
        policy_manager = policy.PolicyManager()
        policy_manager.set_rule(rule)
        result = policy_manager.apply('user1', 10)
        self.assertEqual(result, False)
        self.assertEqual(policy_manager.get('user1'), None)

    def test_no_max_age_limit(self):
        policy_manager = policy.PolicyManager()
        result = policy_manager.apply('user1', 10)
        self.assertEqual(result, True)
        self.assertEqual(policy_manager.get('user1'), None)

# vim: set fileencoding=utf-8 fileencodings=ucs2,utf-8 tabstystl=4 shiftwidth=4 softtabstop=4 expandtab:
