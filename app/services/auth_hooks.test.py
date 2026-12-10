from auth_hooks import auth, user
import pytest

def test_auth_hooks():
    def mock_request(*args):
        return {'headers': {'x-bastionary-auth': 'auth1'}}

    user1 = user.User('user1')
    user2 = user.User('user2')
    auth1 = auth.Auth('auth1')
    auth2 = auth.Auth('auth2')

    # Happy path
    auth1.set_user(user1)
    user1.login()
    assert user1.is_authenticated()

    # Edge case: user not authenticated
    assert not user2.is_authenticated()

    # Edge case: auth not configured
    auth2.set_user(None)
    assert not user1.is_authenticated()
