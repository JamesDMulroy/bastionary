# -*- coding: utf-8 -*-

import pytest
from . import email_service

@pytest.mark.unit
def test_email_service_happy_path():
    # Create a mock email message and a mock email address
    message = {
        "subject": "Hello, world!",
        "body": "This is a test email.",
        "to": "recipient@example.com"
    }
    email_service = email_service.EmailService("sender@example.com")
    sent_message = email_service.send_email(message)

    # Check that the email was sent successfully
    assert sent_message is not None

@pytest.mark.unit
def test_email_service_empty_message():
    # Test that an empty message raises a ValueError
    email_service = email_service.EmailService("sender@example.com")
    with pytest.raises(ValueError):
        email_service.send_email({})

@pytest.mark.unit
def test_email_service_bad_recipient():
    # Test that a bad recipient raises a ValueError
    message = {
        "subject": "Hello, world!",
        "body": "This is a test email.",
        "to": "invalid:recipient"
    }
    email_service = email_service.EmailService("sender@example.com")
    with pytest.raises(ValueError):
        email_service.send_email(message)
