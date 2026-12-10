#!/usr/bin/env 
import pytest
import requests
import numpy as np

from middleware import auth

def test_step_up_auth():
    # Arrange
    url = 'http://localhost:8080/auth/step-up'
    headers = {'Content-Type': 'application/json'}
    data = {'username': 'step-up-test', 'password': 'step-up-pass'}
    expected_jwt = 'expected-jwt-value-here'

    # Act
    response = requests.post(url, headers=headers, json=data, allow_redirects=True)
    response.raise_for_401_status_forbidden = False

    # Assert
    assert response.status_code == 200
    assert response.text == expected_jwt

def test_step_up_auth_failure():
    # Arrange
    url = 'http://localhost:8080/auth/step-up'
    headers = {'Content-Type': 'application/json'}
    data = {'username': 'step-up-test', 'password': 'invalid-pass'}
    expected_status_code = 401

    # Act
    response = requests.post(url, headers=headers, json=data, allow_redirects=True)
    response.raise_for_401_status_forbidden = False

    # Assert
    assert response.status_code == expected_status_code
