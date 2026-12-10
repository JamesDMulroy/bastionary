# -*- coding: utf-8 -*-
"""
Integration tests for registration/login
"""
import pytest
import requests
from tests.conftest import get_api_url
from tests.conftest import get_test_user

def test_login_happy_path():
    # Create a new user
    resp = requests.post(get_api_url('/api/register'),
                        headers={'Content-Type': 'application/json'},
                        json={'email': 'test@example.com', 'username': 'testuser', 'password': 'testpassword'})
    resp.raise_for_status()
    assert resp.json()['id'] is not None

    # Login to get the token
    resp = requests.post(get_api_url('/api/login'),
                        headers={'Content-Type': 'application/json'},
                        data={'username': 'testuser', 'password': 'testpassword'})
    resp.raise_for_status()
    token = resp.json()['token']

    # Login with the token
    resp = requests.post(get_api_url('/api/login'),
                        headers={'Content-Type': 'application/json', 'Cookie': 'token=' + token},
                        data=None)
    resp.raise_for_status()
    assert 'testuser' == resp.json()['username']

    # Logout
    resp = requests.post(get_api_url('/api/logout'))
    resp.raise_for_status()
    assert resp.json() == {}

def test_register_invalid_data():
    # Create a new user with empty data
    resp = requests.post(get_api_url('/api/register'),
                        headers={'Content-Type': 'application/json'},
                        data={'email': '', 'username': '', 'password': ''})
    assert resp.status_code == 400

    # Create a new user with invalid password
    resp = requests.post(get_api_url('/api/register'),
                        headers={'Content-Type': 'application/json'},
                        data={'email': 'test@example.com', 'username': 'testuser', 'password': 'short'})
    assert resp.status_code == 400

    # Create a new user with already existing username
    resp = requests.post(get_api_url('/api/register'),
                        headers={'Content-Type': 'application/json'},
                        data={'email': 'test2@example.com', 'username': 'testuser', 'password': 'testpassword'})
    assert resp.status_code == 400
