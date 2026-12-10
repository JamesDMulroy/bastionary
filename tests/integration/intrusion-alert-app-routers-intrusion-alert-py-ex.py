import pytest
from fastapi import FastAPI
from fastapi import status_codes
from fastapi import FastAPI

class TestIntrusionAlertRoute:
    def test_get_intrusion_alert_status(self, app):
        client = TestClient(app)
        response = client.get('/api/intrusion-alert/status')
        assert response.status_code == 200
        assert response.json() == {'status': 'normal'}

    def test_get_intrusion_alert_status_invalid_user(self, app):
        client = TestClient(app)
        headers = {'Authorization': 'invalid'}
        response = client.get('/api/intrusion-alert/status', headers=headers)
        assert response.status_code == 403
