# -*- coding: utf-8 -*-
from __future__ import print_function
from datetime import datetime, timedelta
from freezegun import freeze, freeze
import pytest
import os
import sys
import unittest
import requests
import json
import numpy as np
import logging
import app
from fastapi import HTTPException, status_code
from tests import base
from tests.mock import mock
from tests.mock import mock
from tests.mock import mock_request
from typing import List

# Define mock user fixture
@pytest.fixture
def user():
    return mock_user

# Test happy path: GET /auth/social/linked
def test_unlink_get_linked_user():
    # Set up test data
    user = base.user()
    # Set up data for mock user
    user.oauth_provider = ['google.com']
    mock_request.get.return_value = requests.Response(
        text='{"oauth_providers": ["google.com", "facebook.com"]}',
        headers={'content-type': 'application/json'},
    )
    # Send request and get response
    response = base.client.get('/auth/social/linked')
    # Check response status code and content
    assert response.status_code == 200
    assert response.json() == {'oauth_providers': ['google.com', 'facebook.com']}

# Test failure path: DELETE /auth/social/linked/{provider} with no other providers
def test_unlink_unsafe_user():
    # Set up test data
    user = base.user()
    user.oauth_provider = ['facebook.com']
    mock_request.delete.return_value = requests.Response(
        status_code=400,
        headers={'content-type': 'application/json'},
        text='{"error": "Cannot unlink the last login method."}',
    )
    # Send request and get response
    response = base.client.delete('/auth/social/linked/google.com')
    # Check response status code and content
    assert response.status_code == 400
    assert response.json() == {'error': 'Cannot unlink the last login method.'}
