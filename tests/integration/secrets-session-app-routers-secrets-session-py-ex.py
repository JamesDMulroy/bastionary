# Test the secrets session endpoint
import pytest
from app.routers import secrets_session

class TestSecretsSession:
    def test_get_secrets_session_status_success(self):
        client = pytest.client
        response = client.get('/api/secrets-session/status')
        assert response.status_code == 200

    def test_get_secrets_session_status_not_found(self):
        client = pytest.client
        response = client.get('/api/secrets-session/not-found')
        assert response.status_code == 404
