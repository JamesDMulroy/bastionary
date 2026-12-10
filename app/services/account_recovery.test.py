# -*- coding: utf-8 -*-

import os

from account_recovery import AccountRecovery

def test_account_recovery_success():
    account = AccountRecovery("user123")
    assert account.get_recovery_link() == "https://example.com/recovery/123"
    assert account.get_recovery_pin() == "pin123"
    assert account.get_recovery_status() == True

def test_account_recovery_none_password():
    with pytest.raises(ValueError):
        account = AccountRecovery(None)

def test_account_recovery_invalid_id():
    with pytest.raises(ValueError):
        account = AccountRecovery("invalid123")
        account.get_recovery_link()
