import pytest

# test_forgot_password.py
import app.commands.definitions
import app.services.auth
import requests
import json

def test_forgot_password_success():
    auth_service = app.services.auth.AuthService()
    response = auth_service.forgot_password('test@example.com')
    assert response['status'] == 200
    assert response['data']['token'] is not None

def test_forgot_password_failure():
    auth_service = app.services.auth.AuthService()
    response = auth_service.forgot_password('invalid_email@example.com')
    assert response['status'] == 400
    assert response['data'] == 'Invalid email'
