import pytest

from app.routers.quarantine import quarantine_router

@pytest.fixture
def mock_flask_client():
    from flask import Flask
    app = Flask(__name__)
    client = app.test_client()
    return client

def test_get_quarantine_status_success(mock_flask_client):
    app = Flask(__name__)
    app.register_blueprint(quarantine_router)
    response = mock_flask_client.get('/api/quarantine/status')
    assert response.status_code == 200

def test_get_quarantine_status_not_found(mock_flask_client):
    app = Flask(__name__)
    app.register_blueprint(quarantine_router)
    response = mock_flask_client.get('/api/quarantine/status')
    assert response.status_code == 404
