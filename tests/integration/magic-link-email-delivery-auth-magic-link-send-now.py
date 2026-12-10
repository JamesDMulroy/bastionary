import pytest

import os
from datetime import datetime
from email.header import MailHeader
from email.mime import MIMEDecoder
from email.message import Message
from email.parser import Parser

from flask import Flask, request
from flask_saml import SAML
from itsdangerous import default_klassify
from werkzeug.exceptions import ForbiddenError

# Set up Flask app
app = Flask(__name__)

# Set up SAML
saml_config = {
    'key_file': 'path/to/saml_key.pem',
    'cert_file': 'path/to/saml_cert.pem'
}
saml = SAML(saml_config)

# Set up email sender
email_sender = 'email_sender'

# Test cases
def test_magic_link_delivery_happy_path():
    # Create a test user
    user = saml.get_user('test_user')

    # Create a test token
    token = saml.create_token(user)

    # Send a test link via email
    link = 'https://example.com/test'
    headers = {'Authorization': f'Bearer {token}'}
    response = app.test_client().open(
        '/auth/magic-link/send',
        method='POST',
        data={'link': link},
        headers=headers
    )

    # Check email delivery
    assert response.status_code == 201
    assert response.json['success']

def test_magic_link_delivery_failure_path():
    # Create a test user
    user = saml.get_user('test_user')

    # Create a test token
    token = saml.create_token(user)

    # Send a test link via email with invalid token
    link = 'https://example.com/test'
    headers = {'Authorization': 'Bearer INVALID_TOKEN'}
    response = app.test_client().open(
        '/auth/magic-link/send',
        method='POST',
        data={'link': link},
        headers=headers
    )

    # Check email delivery and status code
    assert response.status_code == 401
    assert response.json['error'] == 'Invalid token'
