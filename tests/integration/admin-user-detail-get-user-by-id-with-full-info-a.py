# -*- coding: utf-8 -*-

import pytest
from fastapi import main as app

from tests.integration.utils import get_client, get_user_id

def test_get_user_detail_success():
    client = get_client()
    response = client.get("/api/admin/user/1")

    assert response.status_code == 200
    assert response.json()[0]['id'] == 1
    assert response.json()[0]['username'] == "admin"
    assert response.json()[0]['role'] == "admin"

def test_get_user_detail_nonexistent_id():
    client = get_client()
    response = client.get("/api/admin/user/99999")

    assert response.status_code == 404
