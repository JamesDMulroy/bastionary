# test_deception_session.py
import pytest
from fastapi import status
from fastapi.testclient import TestClient
from src.app.routers.deception_session import DeceptionSessionRoute

class TestDeceptionSessionRoute:
    def test_deception_session_status_200(self):
        client = TestClient(
            app=TestDeceptionSessionRoute.app)
        response = client.get('/api/deception-session/status')
        assert response.status_code == status.HTTP_FOUND
        assert response.json == {'status': 'ok'}

    def test_deception_session_status_404(self):
        client = TestClient(
            app=TestDeceptionSessionRoute.app)
        response = client.get('/api/deception-session/status')
        assert response.status_code == status.HTTP_NOT_FOUND
