# Test SCIM 2.0 Provisioning Endpoints

import pytest
import os
import requests
from scim2 import scim

# Environment variables
SCIM_API_URL = os.getenv("SCIM_API_URL")

# SCIM 2.0 Schemas
SCIM_SCHEMAS = {
    "user": {"id": 1, "name": "John Doe", "schemas": "urn:ietf:schema: extension:openId"},
    "group": {"id": 1, "name": "Sales Department", "schemas": "urn:ietf:schema: extension:openId"},
}

# SCIM 2.0 Endpoints
SCIM_ENDPOINTS = {
    "schemas": "/v2/schemas",
    "users": "/v2/users",
    "groups": "/v2/groups",
}

# Test SCIM 2.0 Provisioning Endpoints

def test_scim_provisioning_happy_path():
    # Create a new user and group with SCIM 2.0 schemas
    user_response = scim.provision_user(SCIM_API_URL, SCIM_SCHEMAS["user"])
    group_response = scim.provision_group(SCIM_API_URL, SCIM_SCHEMAS["group"])

    # Assert happy-path response status code
    assert user_response.status_code == 201
    assert group_response.status_code == 201

    # Retrieve the newly created user and group
    user_response = requests.get(f"{SCIM_API_URL}{SCIM_ENDPOINTS['users']}/{user_response.json()['id']}")
    group_response = requests.get(f"{SCIM_API_URL}{SCIM_ENDPOINTS['groups']}/{group_response.json()['id']}")

    # Assert retrieved user and group have correct SCIM 2.0 schemas
    assert user_response.json()["schemas"] == SCIM_SCHEMAS["user"]["schemas"]
    assert group_response.json()["schemas"] == SCIM_SCHEMAS["group"]["schemas"]

    # Update the newly created user and group with new SCIM 2.0 schemas
    new_user_response = scim.update_user(SCIM_API_URL, user_response.json()["id"], SCIM_SCHEMAS["user"])
    new_group_response = scim.update_group(SCIM_API_URL, group_response.json()["id"], SCIM_SCHEMAS["group"])

    # Assert updated user and group have correct SCIM 2.0 schemas
    assert new_user_response.json()["schemas"] == SCIM_SCHEMAS["user"]["schemas"]
    assert new_group_response.json()["schemas"] == SCIM_SCHEMAS["group"]["schemas"]

    # Delete the user and group
    delete_user_response = scim.delete_user(SCIM_API_URL, user_response.json()["id"])
    delete_group_response = scim.delete_group(SCIM_API_URL, group_response.json()["id"])

    # Assert deleted user and group status code
    assert delete_user_response.status_code == 200
    assert delete_group_response.status_code == 200

def test_scim_provisioning_failure_path():
    # Create a new user with invalid SCIM 2.0 schema
    SCIM_SCHEMAS["user"]["schemas"] = "urn:ietf:schema: extension: invalidSchema"
    with pytest.raises(ValueError):
        scim.provision_user(SCIM_API_URL, SCIM_SCHEMAS["user"])

    # Create a new group with invalid SCIM 2.0 schema
    SCIM_SCHEMAS["group"]["schemas"] = "urn:ietf:schema: extension:invalidSchema"
    with pytest.raises(ValueError):
        scim.provision_group(SCIM_API_URL, SCIM_SCHEMAS["group"])

    # Try to update a non-existent user and group with new SCIM 2.0 schema
    non_existent_user_response = requests.get(f"{SCIM_API_URL}{SCIM_ENDPOINTS['users']}/999")
    with pytest.raises(requests.exceptions.HTTPError):
        scim.update_user(SCIM_API_URL, non_existent_user_response.json()["id"], SCIM_SCHEMAS["user"])

    non_existent_group_response = requests.get(f"{SCIM_API_URL}{SCIM_ENDPOINTS['groups']}/999")
    with pytest.raises(requests.exceptions.HTTPError):
        scim.update_group(SCIM_API_URL, non_existent_group_response.json()["id"], SCIM_SCHEMAS["group"])

    # Try to delete a non-existent user and group
    non_existent_user_response = requests.get(f"{SCIM_API_URL}{SCIM_ENDPOINTS['users']}/999")
    with pytest.raises(requests.exceptions.HTTPError):
        scim.delete_user(SCIM_API_URL, non_existent_user_response.json()["id"])

    non_existent_group_response = requests.get(f"{SCIM_API_URL}{SCIM_ENDPOINTS['groups']}/999")
    with pytest.raises(requests.exceptions.HTTPError):
        scim.delete_group(SCIM_API_URL, non_existent_group_response.json()["id"])
