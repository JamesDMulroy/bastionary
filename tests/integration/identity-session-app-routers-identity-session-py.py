# -*- coding: utf-8

import pytest
import requests

class TestIdentitySessionAPI:
    def test_identity_session_status_success(self):
        response = requests.get('http://localhost:8000/api/identity-session/status')
        assert response.status_code == 200

    def test_identity_session_status_failure(self):
        response = requests.get('http://localhost:8000/api/identity-session/does-not-exist')
        assert response.status_code == 404
