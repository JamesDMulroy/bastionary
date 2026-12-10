# -*- coding: utf-8 -*-
import pytest
import json
import requests
from tests import test_base
from tests import test_config

@pytest.mark.parametrize("path, status_code, expected_result", [
    ('/api/quota-audit/status', 200, {'quota_used': 0, 'quota_total': 100, 'quota_remaining': 100}),
    ('/api/quota-audit/status', 404, 'Error: Not Found'),
])
def test_quota_audit_status(client, path, status_code, expected_result):
    headers = {'Accept': 'application/json', 'Content-Type': 'application/json'}
    response = client.get(path, headers=headers)
    assert response.status_code == status_code
    if status_code == 200:
        result = json.loads(response.get_data().decode())
        assert result == expected_result

@pytest.mark.parametrize("path, status_code, expected_message", [
    ('/api/quota-audit/status', 500, 'Internal Server Error'),
    ('/api/quota-audit/status', 501, 'Not Implemented'),
    ('/api/quota-audit/status', 502, 'Bad Gateway'),
])
def test_quota_audit_status_failure(client, path, status_code, expected_message):
    headers = {'Accept': 'application/json', 'Content-Type': 'application/json'}
    response = client.get(path, headers=headers)
    assert response.status_code == status_code
    if status_code == 500:
        assert response.text == expected_message
