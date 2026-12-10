"""
# test_account_lockout.py

import unittest
from app import definitions
from app import accounts
import time
import datetime

class TestAccountLockout:
    def setup(self):
        self.account = accounts.Account('test_account')

    def test_account_lockout_after_five_failures(self):
        self.account.fail_count = 5
        self.account.failure_time = time.time()
        self.account.lockout_time = self.account.failure_time + 15 * 60
        self.account.update()
        self.assertEqual(self.account.locked, True)
        time.sleep(30 * 60)
        self.assertEqual(self.account.locked, False)

    def test_account_lockout_reset_after_30_minutes(self):
        self.account.lockout_time = time.time() - 30 * 60 - 1
        self.account.update()
        self.assertEqual(self.account.locked, True)
        self.account.update()
        self.assertEqual(self.account.locked, False)

class TestAccountLockoutService:
    def setup(self):
        self.service = accounts.AccountLockoutService()

    def test_no_failures(self):
        self.service.lockout(self.account)
        self.assertEqual(self.account.locked, False)

    def test_five_failures(self):
        self.account.fail_count = 5
        self.account.failure_time = time.time()
        self.account.lockout_time = self.account.failure_time + 15 * 60
        self.account.update()
        self.service.lockout(self.account)
        self.assertEqual(self.account.locked, True)

    def test_auto_reset_after_30_minutes(self):
        self.account.lockout_time = time.time() - 30 * 60 - 1
        self.account.update()
        self.service.lockout(self.account)
        self.assertEqual(self.account.locked, True)
        self.account.update()
        self.assertEqual(self.account.locked, False)

class TestAccountServiceTests:
    def setup(self):
        self.service = accounts.AccountService()

    def test_get_account_lockout_time(self):
        self.account.fail_count = 5
        self.account.failure_time = time.time()
        self.account.lockout_time = 0
        self.account.update()
        self.assertGreaterEqual(self.service.get_account_lockout_time(self.account), 15 * 60)

    def test_account_is_locked(self):
        self.account.locked = True
        self.account.lockout_time = 0
        self.account.update()
        self.assertEqual(self.service.account_is_locked(self.account), True)

    def test_account_is_unlocked(self):
        self.account.lockout_time = 0
        self.account.update()
        self.assertEqual(self.service.account_is_locked(self.account), False)
"""
