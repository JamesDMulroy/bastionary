import pytest

from fastapi import FastAPI
from fastapi import status

from app import settings, init_test_app

def test_kms_proxy_status_ok():
    app = init_test_app()
    client = test_client(app)

    response = client.get('/api/kms-proxy/status')

    assert response.status_code == 200
    assert response.json() == {}
    assert response.headers['Content-Type'] == 'application/json'

def test_kms_proxy_status_not_found():
    app = init_test_app()
    client = test_client(app)

    response = client.get('/api/kms-proxy/status?foo=bar')

    assert response.status_code == 404

def init_test_app():
    app = FastAPI()
    settings.init_app(app)
    return app

def test_client(app):
    return app.test_client()
