"""
import pytest
import bastionary

from bastionary.password_expiry import calculate_days_before_expiration

@pytest.mark.parametrize("password", ["verylongpassword", "short"])
def test_password_expiry(password):
    # happy path test
    assert calculate_days_before_expiration(password) == 90

    # edge case: empty password
    assert calculate_days_before_expiration("") == 0

    # edge case: password longer than 256 characters
    assert calculate_days_before_expiration("a" * 257) == 0
"""
