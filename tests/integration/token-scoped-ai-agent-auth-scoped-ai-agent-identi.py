#!/usr/bin/env python
"""
Test token-scoped agent auth

"""

import pytest
from fastapi import FastAPI
from fastapi import Security, Depends
from fastapi.security import APIKeyCredentials
from fastapi import FastAPI
from pytest import mark

# Set up test app and key
app = FastAPI()
key = 'your-secret-key'
secret = 'your-secret-secret'

# Test token-scoped agent auth
def test_agent_auth_success():
    # Set up test client
    client = Client(app)

    # Get initial auth token
    initial_token = client.get('/auth/agent-token')

    # Create new credentials with new token
    credentials = APIKeyCredentials(initial_token)

    # Get new auth token using scoped agent auth
    new_token = client.get('/auth/agent-token', headers=credentials)

    # Check if new token is not equal to initial token
    assert new_token != initial_token

# Test token-scoped agent auth failure
def test_agent_auth_failure():
    # Set up test client
    client = Client(app)

    # Get initial auth token
    initial_token = client.get('/auth/agent-token')

    # Create new credentials with invalid token
    credentials = APIKeyCredentials('invalid-token')

    # Get new auth token using scoped agent auth
    new_token = client.get('/auth/agent-token', headers=credentials)

    # Check if new token is not None
    assert new_token is not None
