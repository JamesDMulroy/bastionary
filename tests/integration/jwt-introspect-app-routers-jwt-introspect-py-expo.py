import logging
from fastapi import status
from fastapi import Depends
from fastapi import HTTPException
from fastapi import APIRouter
from fastapi import Request
import pytest
import json
import jwt
import datetime
import uuid
import pytz
from app.routers import utils
from app.models import User
from app.dependencies import get_current_user
from main import get_db

async def test_jwt_introspect_status_happy_path(test_client):
    user = create_test_user()
    response = test_client.get('/api/jwt-introspect/status')
    assert response.status_code == 200
    assert response.json()['user_id'] == user['id']
    assert response.json()['user_name'] == user['name']
    assert response.json()['user_email'] == user['email']
    assert response.json()['user_role'] == user['role']

def create_test_user():
    return {
        'id': 1,
        'name': 'Test User',
        'email': 'test@example.com',
        'role': 'admin'
    }

async def test_jwt_introspect_status_invalid_token(test_client):
    response = test_client.get('/api/jwt-introspect/status')
    assert response.status_code == 401
    assert response.json()['error'] == 'Invalid token'

def test_config():
    pass
