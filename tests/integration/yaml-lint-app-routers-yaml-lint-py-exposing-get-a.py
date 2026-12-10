import pytest

from fastapi import FastAPI, FastAPI
from fastapi.requests import Request
from fastapi.responses import TextResponse
from fastapi.routing import APIRoute

from app import get_app
from app.routes import yaml_lint

from app.routers.yaml_lint import YamlLintRoute
from app.settings import Settings

@pytest.fixture
def test_client():
    app = get_app()
    return FastAPI.test_client(app)

def test_yamllint_status(test_client):
    response = test_client.get('/api/yaml-lint/status')
    assert response.status_code == 200
    assert response.json() == {'ok': True}

def test_yamllint_status_unauthorized(test_client):
    response = test_client.get('/api/yaml-lint/status', headers={'Authorization': 'Bearer invalid'})
    assert response.status_code == 401
    assert response.json() == {'ok': False}
