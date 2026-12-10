import pytest
import services.account_recovery
import json
import os

def test_account_recovery_happy_path():
    # Given: Session 35 (loop-2)
    os.environ['BASTIONARY_SESSION_35'] = '2'
    session_35 = services.account_recovery.Session('35', '2')
    # Given: Account recovery request
    account_id = '12345'
    code = '123456'
    response = session_35.send_request('/account-recovery/request', {
        'account_id': account_id,
        'code': code
    })
    # Then: Response should contain expected data
    assert response == {
        'status': 'OK',
        'code': '123456',
        'expires_at': '2023-02-20T14:30:00.000000'
    }

def test_account_recovery_failure_path():
    # Given: Session 35 (loop-2)
    os.environ['BASTIONARY_SESSION_35'] = '2'
    session_35 = services.account_recovery.Session('35', '2')
    # Given: Invalid account ID
    account_id = None
    code = '123456'
    response = session_35.send_request('/account-recovery/request', {
        'account_id': account_id,
        'code': code
    })
    # Then: Response should contain expected error message
    assert response == {
        'status': 'ERROR',
        'message': 'Invalid account ID'
    }
