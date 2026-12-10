# -*- coding: utf-8 -*-
import pytest

from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.routers.edr_session import EDRSessionStatusRouter

class TestEZRSessionStatus:
    def test_status(self):
        client = TestClient(app)
        response = client.get('/api/edr-session/status')
        assert response.status_code == 200

    def test_no_token(self):
        client = TestClient(app)
        response = client.get('/api/edr-session/status')
        assert response.status_code == 401
