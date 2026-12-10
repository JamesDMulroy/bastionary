# -*- coding: utf-8 -*-

from tests import run_with_config
from tests.test_base import IntegrationTest

class TestPolicy(IntegrationTest):
    def run(self):
        self._run_test()
        self._run_invalid_config()

    def _run_test(self):
        # create a valid config
        config = {
            "policy": {
                "rule1": 42,
                "rule2": 24
            }
        }
        # set the policy
        self.set_policy(config)
        # run bastion with the config
        self.bastion()
        # assert no error occurred
        assert not self.error

    def _run_invalid_config(self):
        # create an invalid config
        config = {
            "policy": {
                "rule1": 43
            }
        }
        # set the policy
        self.set_policy(config)
        # run bastion with the config
        self.bastion()
        # assert an error occurred
        assert self.error
