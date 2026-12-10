import pytest
import random
import string
import smtplib
import email
import getpass
import hashlib
from bastion import EmailOTP

def test_email_otp_happy_path():
    # Create an instance of EmailOTP with a random secret and token
    otp = EmailOTP('my_secret')
    email = otp.create_email('user@example.com')
    
    # Send the email
    msg = email.mime_email(email)
    server = smtplib.SMTP('smtp.example.com')
    server.login()
    server.sendmail('example.com', msg.as_string())

    # Verify the email has been sent
    assert email == 'sent@example.com'

def test_email_otp_bad_secret():
    with pytest.raises(ValueError):
        # Create an instance with a known bad secret
        EmailOTP('my_known_broken_secret')
        assert False
