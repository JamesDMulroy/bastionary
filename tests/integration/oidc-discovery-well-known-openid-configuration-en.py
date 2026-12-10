#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import requests
import json
from unittest.mock import patch
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import Request
from fastapi import HTTPException
from fastapi import status_codes
from typing import Dict, List, Any

def test_openid_discovery_endpoint_happy_path():
    # Create a new instance of the app
    app = FastAPI()

    # Create a mock server to test the endpoint
    from fastapi.testclient import TestClient

    client = TestClient(app)

    # Get the endpoint
    endpoint = "/.well-known/openid-configuration"

    # Send a GET request to the endpoint and check if it returns a success response
    response = client.get(endpoint)
    assert response.status_code == status_codes.status.HTTP_OK

    # Test that the response contains the expected JSON data
    assert response.json == {
        "grant_types": ["client_id"],
        "response_types": ["code"]
    }

def test_openid_discovery_endpoint_failure_path():
    # Create a new instance of the app
    app = FastAPI()

    # Create a mock server to test the endpoint
    from fastapi.testclient import TestClient

    client = TestClient(app)

    # Get the endpoint
    endpoint = "/.well-known/openid-configuration"

    # Send a POST request to the endpoint and check if it raises an exception
    with pytest.raises(HTTPException):
        client.post(endpoint)

    # Test that the response status code is a 405 (Method Not Allowed)
    response = client.post(endpoint)
    assert response.status_code == status_codes.status.HTTP_METHOD_NOT_ALLOWED
