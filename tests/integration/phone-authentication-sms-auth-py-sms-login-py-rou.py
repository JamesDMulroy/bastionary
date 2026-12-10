# This is the integration test for Phone Authentication feature

from pytest import main
from app.services.sms_mfa import SMSLogin, SMSAuth

def test_phone_authentication_happy_path():
    # Create a new SMSAuth instance
    auth = SMSAuth()
    # Login with valid phone number and OTP
    login = SMSLogin('1234567890', '123456')
    assert login.is_authenticated is True

def test_phone_authentication_invalid_phone_number():
    # Create a new SMSAuth instance
    auth = SMSAuth()
    # Login with invalid phone number
    login = SMSLogin('1111111111', '123456')
    assert login.is_authenticated is False
