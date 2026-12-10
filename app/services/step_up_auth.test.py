"""step_up_auth.py"""
from .step_up import step_up as step_up

def test_step_up_auth():
    # Happy Path
    step_up_auth = step_up.auth('test_auth')
    assert step_up_auth == 'test_auth'

    # Auth Not Found
    step_up_auth = step_up.auth('nonexistent_auth')
    assert step_up_auth is None

    # Auth None
    step_up_auth = step_up.auth(None)
    assert step_up_auth is None
