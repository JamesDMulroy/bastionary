#!/usr/bin/env python

# -*- coding: utf-8 -*-

import pytest
import requests
import json
from unittest.mock import patch

# Define test fixtures
@pytest.fixture
def client():
    from main import app, test_client
    return test_client

def test_sandbox_eval_status(client):
    # Create a fake request
    response = client.get('/api/sandbox-eval/status')
    # Assert status code is 200
    assert response.status_code == 200

def test_sandbox_eval_status_bad_request(client):
    # Create a fake request with bad request body
    bad_request = {'a': 'invalid', 'b': 1}
    response = client.get('/api/sandbox-eval/status', data=bad_request)
    # Assert status code is 400
    assert response.status_code == 400
