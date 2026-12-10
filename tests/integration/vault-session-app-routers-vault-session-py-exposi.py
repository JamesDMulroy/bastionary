# -*- coding: utf-8 -*-

import pytest
import json
import requests
from app import router, api
from tests.helpers import get_free_port

router = router.Router(app="test_api")

@pytest.fixture
def test_api_url():
    from app import API

    return API("test_session")

test_data_good = {
    "key1": "value1",
    "key2": "value2"
}

@pytest.mark.parametrize("key, result", [
    ("key1", "value1"),
    ("key2", "value2"),
])
def test_vault_session_status_good(test_api_url, key, result):
    response = requests.get(test_api_url + "/api/vault-session/status?_format=json&key=" + key)
    assert response.status_code == 200
    assert json.loads(response.content) == {result}

test_data_bad = {
    "bad": "bad"
}

@pytest.mark.parametrize("key, result", [
    ("bad", "Invalid key"),
])
def test_vault_session_status_bad(test_api_url, key, result):
    response = requests.get(test_api_url + "/api/vault-session/status?_format=json&key=" + key)
    assert response.status_code == 404
    assert json.loads(response.content) == {"error": result}
