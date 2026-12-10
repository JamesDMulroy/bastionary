import pytest
import json
import logging
import os
import re
from unittest.mock import patch
from typing import List, Dict
from app import services
from app import models
from app import config
from app import exceptions

def test_scim_provision_happy_path():
    # Mock out the SCIM API URL and headers
    with patch('requests.get') as get:
        get.return_value.status_code = 200
        get.return_value.json.return_value = {
            "schemas": {
                "core": {
                    "description": "core schema"
                }
            },
            "resources": {
                "users": {
                    "description": "users resource"
                }
            }
        }

    # Mock out the SCIM API response with the user object
    def mock_get_user(_):
        return {
            "id": "12345",
            "displayName": "John Doe",
            "schemas": ["urn:ietf:scim:2.0:User"]
        }

    get.return_value.json.return_value = mock_get_user

    # Mock out the SCIM API response with the user object in the response body
    def mock_get_user_body():
        return {
            "schemas": ["urn:ietf:scim:2.0:User"],
            "id": "12345",
            "displayName": "John Doe"
        }

    with patch('requests.post') as post:
        get.return_value.json.return_value = mock_get_user_body
        post.return_value.return_value = {
            "status": 200,
            "data": mock_get_user_body
        }

    # Provision the user using the SCIM service
    user = services.SCIM().provision_user("john.doe@example.com", {"displayName": "John Doe"})

    # Assert that the user object is correct
    assert user["displayName"] == "John Doe"

def test_scim_provision_failure_path():
    # Mock out the SCIM API response with an error status code
    def mock_get_status_code():
        return 500

    # Mock out the SCIM API response with an error message
    def mock_get_error_message():
        return {
            "error": "error",
            "message": "SCIM API error"
        }

    with patch('requests.get') as get:
        get.return_value.status_code = 500
        get.return_value.json.return_value = mock_get_error_message()

    with patch('requests.post') as post:
        post.return_value.status_code = 500

    # Provision the user using the SCIM service
    with pytest.raises(services.SCIMError) as e:
        services.SCIM().provision_user("john.doe@example.com", {"displayName": "John Doe"})

    # Assert that the exception is raised with the correct message
    assert str(e.value) == "SCIM API error"

class SCIMServiceMock:
    def __init__(self, config):
        self.config = config

    def provision_user(self, email, attributes):
        # Simulate calling the SCIM API
        get = requests.get(self.config.get("SCIM_API_URL"), headers=self.config.get("SCIM_API_HEADERS"))
        post = requests.post(self.config.get("SCIM_API_URL"), headers=self.config.get("SCIM_API_HEADERS"))
        return self.get_user(get, post, email, attributes)

    def get_user(self, get, post, email, attributes):
        # Simulate calling the SCIM API get method
        get.return_value.status_code = 200
        get.return_value.json.return_value = {
            "id": "12345",
            "displayName": "John Doe",
            "schemas": ["urn:ietf:scim:2.0:User"]
        }
        return get.return_value.json().get("schemas")
