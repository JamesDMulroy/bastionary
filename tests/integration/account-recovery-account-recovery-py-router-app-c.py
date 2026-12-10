# import pytest

from . import app

def test_account_recovery_happy_path():
    router = app.Router()
    router.add_command('GET /account_recovery', app.commands.account_recovery.AccountRecoveryCommand())
    assert router.get('/account_recovery').status_code == 200

def test_account_recovery_invalid_request():
    router = app.Router()
    router.add_command('GET /account_recovery', app.commands.account_recovery.AccountRecoveryCommand())
    response = router.get('/account_recovery')
    assert response.status_code == 404
