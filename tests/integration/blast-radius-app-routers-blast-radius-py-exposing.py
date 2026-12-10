# test_blast_radius.py
from typing import Dict

import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRoute

from src.main import app

def test_blast_radius_get_status():
    # Given
    response = app.test_client().get('/api/blast-radius/status')
    assert response.status_code == status.HTTP_OK

def test_blast_radius_get_status_invalid_request():
    # Given
    with app.test_client().session.expire():
        response = app.test_client().get('/api/blast-radius/invalid/endpoint')
        assert response.status_code == status.HTTP_BAD_REQUEST
        assert response.json == {'error': 'Invalid endpoint'}
