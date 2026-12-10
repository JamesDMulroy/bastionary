# -*- coding: utf-8 -*-
import pytest
import requests
from your_project.settings import settings
from rest_framework import status
from your_project import api
from oauth_introspect_audit import OAuthIntrospectAuditRouter

@pytest.mark.parametrize("request_method, status_code, response_data", [
    ('GET', 200, 'OK'),
    ('GET', 403, 'Forbidden'),
    ('POST', 405, 'Method Not Allowed'),
    ('PUT', 405, 'Method Not Allowed'),
    ('DELETE', 405, 'Method Not Allowed'),
])
def test_oauth_introspect_audit_status(request_method, status_code, response_data):
    url = f'{settings.API_URL}/api/oauth-introspect-audit/status'
    response = requests.request(request_method, url)
    assert response.status_code == status_code
    assert response.json() == response_data
