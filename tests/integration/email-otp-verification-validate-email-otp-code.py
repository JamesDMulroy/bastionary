# test_email_otp.py
import pytest
from bastion.core import EmailOTPValidator

def test_email_otp_valid():
    otp = "123456"
    validator = EmailOTPValidator(otp, "user@example.com")
    assert validator.is_valid()

def test_email_otp_invalid():
    otp = "123456"
    validator = EmailOTPValidator(otp, "user@example.com")
    assert not validator.is_valid()
