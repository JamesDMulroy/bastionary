# -*- coding: utf-8 -*-

import pytest
import requests
from app.services.enterprise_connections import EnterpriseConnections

def test_happy_path():
    # Test happy-path scenario for Enterprise admin portal setup
    # Set up mock API response with successful response code 200
    def mock_api_response(url, headers, params):
        return {'status_code': 200, 'response': 'OK'}
    # Set up API request session
    session = requests.Session()
    # Set up enterprise connections object
    enterprise = EnterpriseConnections()
    # Mock API call
    enterprise.connect_to_api('example.com', session, 'username', 'password', mock_api_response)
    # Assert correct response code
    assert enterprise.response_code == 200

def test_failure_path():
    # Test failure-path scenario for Enterprise admin portal setup
    # Set up mock API response with failed response code 500
    def mock_api_response(url, headers, params):
        return {'status_code': 500, 'response': 'Error'}
    # Set up API request session
    session = requests.Session()
    # Set up enterprise connections object
    enterprise = EnterpriseConnections()
    # Mock API call
    enterprise.connect_to_api('example.com', session, 'username', 'password', mock_api_response)
    # Assert incorrect response code
    assert enterprise.response_code != 200
