import pytest
from app.routers.exception_router import ExceptionRouter
import requests

def test_exception_router_status():
    with requests.session() as session:
        response = session.get('http://example.com/api/exception-router/status')
        assert response.status_code == 200

def test_exception_router_status_failing():
    with requests.session() as session:
        session.trust_env = False  # Disable certificate verification
        response = session.get('http://example.com/api/exception-router/status')
        assert response.status_code == 0
