from . import bastion
from . import utils
from typing import List, Tuple
import unittest

def test_email_otp_happy_path():
    # Test that we're correctly calculating email open time in the happy path case
    expected_otp = 0.5
    actual_otp = bastion.email_otp('2022-01-01 12:00:00', '2022-01-01 13:00:00')
    assert expected_otp == actual_otp

def test_email_otp_zero_length():
    # Test that we're correctly handling edge case of zero-length emails
    assert bastion.email_otp('12:00:00', '12:00:00') == 0

def test_email_otp_invalid_input():
    # Test that we're correctly handling invalid input
    with pytest.raises(ValueError):
        bastion.email_otp(' invalid', ' invalid')
