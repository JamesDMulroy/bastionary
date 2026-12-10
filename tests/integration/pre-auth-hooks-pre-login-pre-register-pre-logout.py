import pytest
import time
from app import services

def test_pre_hooks_blocking_true():
    # given
    auth_hooks_service = services.AuthHooksService(
        config={'timeout': 1}
    )
    # when
    with pytest.raises(services.BlockingError):
        auth_hooks_service.pre_login('user1')
        auth_hooks_service.pre_register('user1')
        auth_hooks_service.pre_logout('user1')

def test_pre_hooks_allow_false_pre_login():
    # given
    auth_hooks_service = services.AuthHooksService(
        config={'allow': False}
    )
    # when
    with pytest.raises(services.BlockingError):
        auth_hooks_service.pre_login('user1')
        assert auth_hooks_service.pre_register('user1')  # should not block
    # then
    assert auth_hooks_service.pre_register('user1')  # should be allowed to call twice
