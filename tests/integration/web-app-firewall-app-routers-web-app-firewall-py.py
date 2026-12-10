import pytest

from app.routers.web_app_firewall import web_app_firewall

@pytest.mark.usefixtures('client')
class TestWebAppFirewall:
    def test_web_app_firewall_success(self, client):
        # Test that the endpoint returns 200
        response = client.get('/api/web-app-firewall/status')
        assert response.status_code == 200

    def test_web_app_firewall_unauthorized(self, client):
        # Test that the endpoint returns 401 when the user is not authenticated
        response = client.get('/api/web-app-firewall/status', headers={'Authorization': 'Bearer invalid-token'})
        assert response.status_code == 401

    def test_web_app_firewall_internal_server_error(self, client):
        # Test that the endpoint returns 500 when the server fails
        response = client.get('/api/web-app-firewall/status', headers={'X-Test-Server-Failure': 'true'})
        assert response.status_code == 500
