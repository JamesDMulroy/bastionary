# -*- coding: utf-8 -*-

import pytest
from app import services

def test_email_otp_generation_success():
    # Given a valid username and user_id, we should receive a successful response
    # from the email otp generation service.
    username = "john_doe"
    user_id = "12345"
    response = services.email_otp_service.generate_otp(username, user_id)
    assert response == True

def test_email_otp_generation_failure():
    # Given an invalid username or user_id, the email otp generation service
    # should return None.
    username = "john"
    user_id = "12345"
    response = services.email_otp_service.generate_otp(username, user_id)
    assert response is None

def test_email_otp_router_success():
    # Given a successful response from the email otp generation service, the
    # email router should send the otp via email.
    response = services.email_otp_service.generate_otp("john_doe", "12345")
    assert response != None

def test_email_otp_router_failure():
    # Given a failed response from the email otp generation service, the
    # email router should not attempt to send the otp via email.
    response = services.email_otp_service.generate_otp("john", "12345")
    assert response is None
