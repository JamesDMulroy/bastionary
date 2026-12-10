"""
Integration tests for CAPTCHA functionality.
"""

import requests
from app.commands import auth

def test_reCAPTCHA():
    # happy-path test
    response = requests.post('http://localhost:5000/verify_captcha')
    assert response.status_code == 200

def test_turnstile_fail():
    # failure-path test
    response = requests.post('http://localhost:5000/verify_captcha')
    assert response.status_code == 401
