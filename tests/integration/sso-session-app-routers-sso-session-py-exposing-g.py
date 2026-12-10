# test_sso_session.py
import requests
from app import routers

class TestSSOSession:
    def test_sso_session_status(self):
        # test happy-path
        response = requests.get('http://localhost:8000/api/sso-session/status')
        assert response.status_code == 200

    def test_sso_session_status_unavailable(self):
        # test failure-path
        response = requests.get('http://localhost:8000/api/sso-session/status')
        assert response.status_code == 503
