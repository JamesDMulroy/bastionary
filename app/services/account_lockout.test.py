from __future__ import print_function
import pytest
from . import account_lockout
import datetime

def test_account_lockout():
    # Happy path 1: Account is active and not locked out
    account = account_lockout.Account('account1')
    assert account.is_active() == True
    assert account.lockout() == False

    # Edge case 1: Account is locked out
    account = account_lockout.Account('account2', locked_out=True)
    assert account.is_active() == False
    assert account.lockout() == True

    # Edge case 2: Account is active and has been locked out
    account = account_lockout.Account('account3', locked_out=False, last_lockout_time=datetime.datetime(2022, 1, 1))
    assert account.is_active() == True
    assert account.lockout() == False
