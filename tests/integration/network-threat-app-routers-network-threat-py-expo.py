# -*- coding: utf-8 -*-
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import status
from fastapi import FastAPI
from app import network_threat
from tests.conftest import app

def test_network_threat_status_success(app):
    client = app.test_client()
    response = client.get('/api/network-threat/status')
    assert response.status_code == 200
    assert response.json() == {'status': 'OK'}

def test_network_threat_status_not_found(app):
    client = app.test_client()
    response = client.get('/api/nonexistent-status')
    assert response.status_code == status.HTTP_STATUS_CODE.NOT_FOUND
    assert response.json() == {'code': 404, 'message': 'Not found'}
