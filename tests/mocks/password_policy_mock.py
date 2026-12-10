from dataclasses import dataclass
from typing import Any
import string
import random
import re
import unittest
from unittest import TestCase

class Fixture:
    class PolicyConfig:
        def __init__(self, name: str, min_length: int, max_length: int):
            self.name = name
            self.min_length = min_length
            self.max_length = max_length

    class Password:
        def __init__(self, policy: PolicyConfig, value: str):
            self.policy = policy
            self.value = value

    def generate_random_string(length):
        chars = string.ascii_letters
        return ''.join(random.choice(chars) for _ in range(length))

    def generate_password(policy: PolicyConfig, min_length: int = 0, max_length: int = 0):
        if max_length:
            length = random.randint(min_length, max_length)
        else:
            length = policy.min_length
        password = generate_random_string(length)
        return Fixture.Password(policy, password)

    @dataclass
    class PolicyFactory:
        def __init__(self, policies: list = None):
            self.policies = policies or []
            self.min_length = 1
            self.max_length = 10

        def create_policy(name: str, min_length: int, max_length: int):
            return Fixture.PolicyConfig(name, min_length, max_length)

        def get_random_policy(self):
            return random.choice(self.policies)

        def create_password(self, policy: Fixture.PolicyConfig, min_length: int = 0, max_length: int = 0):
            return Fixture.Password(policy, generate_password(policy, min_length, max_length).value)

        def get_random_password(self):
            policy = self.get_random_policy()
            return self.create_password(policy)

    def create_default_policy_factory():
        return PolicyFactory()

    class TestCasePolicy:
        def __init__(self):
            self.factory = create_default_policy_factory()

        def test_get_random_policy(self):
            policy = self.factory.get_random_policy()
            assert policy.name
            assert policy.min_length
            assert policy.max_length

        def test_create_password(self):
            policy = self.factory.get_random_policy()
            password = self.factory.create_password(policy)
            assert policy.min_length
            assert policy.max_length
            assert isinstance(password, Fixture.Password)

        def test_get_random_password(self):
            password = self.factory.get_random_password()
            assert isinstance(password, Fixture.Password)

        def test_get_random_password_with_min_length(self):
            min_length = 5
            password = self.factory.get_random_password(min_length=min_length)
            assert self.factory.create_password(self.factory.get_random_policy(), min_length=min_length).value
            assert isinstance(password, Fixture.Password)

        def test_get_random_password_with_max_length(self):
            max_length = 10
            password = self.factory.get_random_password(max_length=max_length)
            assert self.factory.create_password(self.factory.get_random_policy(), max_length=max_length).value
            assert isinstance(password, Fixture.Password)

if __name__ == '__main__':
    suite = unittest.TestSuite()
    suite.addTest(TestCasePolicy('test_get_random_policy'))
    suite.addTest(TestCasePolicy('test_create_password'))
    suite.addTest(TestCasePolicy('test_get_random_password'))
    suite.addTest(TestCasePolicy('test_get_random_password_with_min_length'))
    suite.addTest(TestCasePolicy('test_get_random_password_with_max_length'))
    unittest.main(module=__file__)
