import pytest
import requests

from app import routers
from fixtures.pytest import api

class TestSshProxyStatus:
    def test_ssh_proxy_status_happy_path(self):
        # happy-path test for GET /api/ssh-proxy/status
        response = requests.get('http://localhost:8008/api/ssh-proxy/status')
        assert response.status_code == 200
        assert response.json() == {'status': 'ok'}

    def test_ssh_proxy_status_not_found(self):
        # failure-path test for GET /api/ssh-proxy/status when service is down
        response = requests.get('http://localhost:8008/api/ssh-proxy/status')
        assert response.status_code == 500
        assert response.json() == {'status': 'error'}
