# -*- coding: utf-8 -*-
import pytest
import requests
import json
from flask import Flask, url_for

def test_passwordless_signup_happy_path():
    # Create test client
    client = app.test_client()

    # Make a post request to the /magic-link endpoint with a magic link
    response = client.post('http://localhost:5000/magic-link')

    # Assert that the response is a 200 OK response
    assert response.status_code == 200

    # Assert that the response contains a valid JSON payload
    assert response.status_code == 200
    assert response.json is not None

    # Assert that the response contains a 'user' key with a valid user ID
    user_id = response.json['user']['id']
    assert isinstance(user_id, int) and user_id > 0

def test_passwordless_signup_failure_path():
    # Create test client
    client = app.test_client()

    # Make a get request to the /magic-link endpoint with an invalid magic link
    response = client.get('http://localhost:5000/magic-link')

    # Assert that the response is a 404 Not Found response
    assert response.status_code == 404
