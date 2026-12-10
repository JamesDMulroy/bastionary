from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import unittest
import os
import time
import hashlib
import hmac
import json
import app
import auth_hooks
import router

class TestAuthHooks(unittest.TestCase):
    def setUp(self):
        self.timeout = 1
        self.hmac_key = 'mysecretkey'
        self.hmac_algo = 'sha256'
        self.pre_hook_name = 'prehook'
        self.post_hook_name = 'posthook'
        self.hmac = hmac.new(self.hmac_key, self.hmac_algo)

    def test_auth_hooks_happy_path(self):
        auth_hooks.set_timeout(self.timeout)
        auth_hooks.set_hmac_key(self.hmac_key, self.hmac_algo)
        prehook = auth_hooks.get_prehook(self.pre_hook_name)
        posthook = auth_hooks.get_posthook(self.post_hook_name)
        self.assertEqual(len(prehook.hooks), 0)
        self.assertEqual(len(posthook.hooks), 0)
        auth_hooks.login('username', 'password')
        self.assertEqual(len(prehook.hooks), 0)
        self.assertEqual(len(posthook.hooks), 0)
        auth_hooks.logout('username')
        self.assertEqual(len(prehook.hooks), 0)
        self.assertEqual(len(posthook.hooks), 0)
        auth_hooks.register('username', 'password')
        self.assertEqual(len(prehook.hooks), 1)
        self.assertEqual(len(posthook.hooks), 1)

    def test_auth_hooks_fail_path(self):
        auth_hooks.set_timeout(1)
        auth_hooks.set_hmac_key('otherkey', 'hmacalgo')
        prehook = auth_hooks.get_prehook(self.pre_hook_name)
        posthook = auth_hooks.get_posthook(self.post_hook_name)
        self.assertEqual(len(prehook.hooks), 0)
        self.assertEqual(len(posthook.hooks), 0)
        with self.assertRaises(auth_hooks.TimeoutError):
            auth_hooks.login('username', 'password')
        self.assertEqual(len(prehook.hooks), 0)
        self.assertEqual(len(posthook.hooks), 0)
        auth_hooks.register('username', 'password')
        self.assertEqual(len(prehook.hooks), 1)
        self.assertEqual(len(posthook.hooks), 1)

if __name__ == '__main__':
    unittest.main()
