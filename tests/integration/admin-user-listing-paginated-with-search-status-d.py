from app import definitions  # type: ignore
import pytest
import requests
import json
import datetime

def test_admin_user_listing_with_pagination_success():
    url = "/api/v1/admin/users"
    response = requests.get(url)
    assert response.status_code == 200
    data = json.loads(response.content)
    assert "users" in data
    assert data["users"][0]["id"] == 1
    assert data["users"][0]["username"] == "admin"

def test_admin_user_listing_with_invalid_pagination():
    url = "/api/v1/admin/users"
    response = requests.get(url, params={"page": 1, "per_page": 10, "status": "active", "date": "2022-01-01"})
    assert response.status_code == 200
    data = json.loads(response.content)
    assert "users" in data
    assert data["users"] == []
