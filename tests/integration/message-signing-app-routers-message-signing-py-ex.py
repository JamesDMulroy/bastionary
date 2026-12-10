import pytest

from app.routers.message_signing import MessageSigning

def test_message_signing_status():
    client = TestClient()
    response = client.get('/api/message-signing/status')
    assert response.status_code == 200

def test_message_signing_status_unauthorized():
    client = TestClient()
    client.set_header('Authorization', None)
    response = client.get('/api/message-signing/status')
    assert response.status_code == 401
