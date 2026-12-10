import pytest
import httpx
import os
import secrets
from app.services.sms_mfa import SMSAuthenticator

settings = {
    'BASTION_TWILIO_SID': 'your_twilio_sid',
    'BASTION_TWILIO_TOKEN': 'your_twilio_token',
    'BASTION_TWILIO_FROM': 'your_twilio_from',
}

def test_send_twilio_happy_path():
    authenticator = SMSAuthenticator(settings)
    response = authenticator._send_twilio()
    assert response is not None

def test_send_twilio_failing_path():
    # Simulate failing Twilio response for test purposes
    httpx_mock = httpx.MockClient('https://api.twilio.com')
    httpx_mock.add_response(
        httpx.Response(
            500,  # Status code indicating internal server error
            headers={'Content-Type': 'application/json'},
            content={'message': 'Error on server'}
        )
    )
    authenticator = SMSAuthenticator(settings)
    response = authenticator._send_twilio()
    assert response is None
