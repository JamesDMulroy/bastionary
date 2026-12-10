# -*- coding: utf-8 -*-

import pytest
import app
from app.services.sms_auth import SMSAuth

class TestPhoneAuth:
    def test_phone_auth_happy_path(self, client):
        # Create a client with a valid phone number
        phone = client.get('1234567890')

        # Check that the client has access
        assert SMSAuth.check(phone)

        # Try to get the same client again
        client2 = client.get(phone)
        assert client2 == phone

    def test_phone_auth_no_phone_number(self):
        # Create a client with no phone number
        client = client.get('')

        # Check that the client has no access
        assert not SMSAuth.check(client)

        # Try to get the same client with no phone number
        client2 = client.get('')
        assert client2 == client
