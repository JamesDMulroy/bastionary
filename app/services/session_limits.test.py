import pytest

from .session_limits import SessionLimits

def test_session_limits_init():
    limits = SessionLimits()
    assert isinstance(limits, SessionLimits)
    assert limits.get_limits() == {}

def test_session_limits_with_default_limit():
    limits = SessionLimits({'default_limit': 1024, 'default_limit_multiplier': 1})
    assert limits.get_limits() == {'default': 1024, 'default_multiplier': 1}
    limits.set_limit('foo', 1024, 1)
    assert limits.get_limits() == {'default': 1024, 'default_multiplier': 1, 'foo': 1024, 'foo_multiplier': 1}

def test_session_limits_invalid_limit_key():
    limits = SessionLimits({'default_limit': 1024, 'default_limit_multiplier': 1})
    with pytest.raises(KeyError, match='Invalid key "invalid_key" in limits'):
        limits.set_limit('invalid_key', 1024, 1)

def test_session_limits_non_integer_multiplier():
    limits = SessionLimits({'default_limit': 1024, 'default_limit_multiplier': 1})
    with pytest.raises(TypeError, match='Multiplier must be an integer'):
        limits.set_limit('foo', 1024, 1.5)
