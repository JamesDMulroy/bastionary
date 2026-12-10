# -*- coding: utf-8 -*-
from __future__ import print_function
import json
from datetime import datetime
import pytest
import requests
from tests.integration.bastion import (
    create_bastion_client,
    get_role_by_id,
    get_roles,
    update_role,
    delete_role,
)
from tests.integration.bastion.utils import make_bastion_client_request

class TestRoleCrud:
    def test_create_role(self):
        client = create_bastion_client()
        response = client.post(
            "/roles",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json={
                "name": "TestRole",
                "description": "Test role",
            },
        )
        assert response.status_code == 201
        assert response.json()["id"]

    def test_get_role(self):
        client = create_bastion_client()
        create_response = client.post(
            "/roles",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json={
                "name": "TestRole",
                "description": "Test role",
            },
        )
        role_id = create_response.json()["id"]
        get_response = client.get(f"/roles/{role_id}")
        assert get_response.status_code == 200
        assert get_response.json()["id"] == role_id
        assert get_response.json()["name"] == "TestRole"
        assert get_response.json()["description"] == "Test role"

    def test_update_role(self):
        client = create_bastion_client()
        create_response = client.post(
            "/roles",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json={
                "name": "TestRole",
                "description": "Test role",
            },
        )
        role_id = create_response.json()["id"]
        updated_data = {
            "name": "UpdatedTestRole",
            "description": "Updated test role",
        }
        update_response = client.put(
            f"/roles/{role_id}",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json=updated_data,
        )
        assert update_response.status_code == 200
        assert update_response.json()["id"] == role_id
        assert update_response.json()["name"] == updated_data["name"]
        assert update_response.json()["description"] == updated_data["description"]

    def test_delete_role(self):
        client = create_bastion_client()
        create_response = client.post(
            "/roles",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json={
                "name": "TestRole",
                "description": "Test role",
            },
        )
        role_id = create_response.json()["id"]
        delete_response = client.delete(f"/roles/{role_id}")
        assert delete_response.status_code == 200
