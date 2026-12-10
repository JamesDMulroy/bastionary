# -*- coding: utf-8 -*-
import pytest
import logging
import requests
from unittest import mock
import json
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi import Request
from fastapi import Security
from fastapi import Depends
from fastapi import APIRouter
from fastapi import Security
from fastapi import Depends
from fastapi.security import Security
from fastapi.security import OAuth2PasswordScheme
from fastapi.security import HTTPBearer
from fastapi import APIRoute
import app
import services
import auth

def test_impossible_travel_success():
    # Given: create an API
    api = FastAPI()

    # Given: create a mock last login IP
    last_login_ip = '192.168.0.1'

    # Given: create a mock current IP
    current_ip = '192.168.0.1'

    # Given: create a mock auth service
    auth_service = mock.Mock()

    # When: set the last login IP and current IP to the same value
    auth_service.get_last_login_ip = mock.Mock(return_value=last_login_ip)
    auth_service.get_current_ip = mock.Mock(return_value=current_ip)

    # Given: create an auth router
    auth_router = APIRouter()

    # Given: create a login endpoint
    @auth_router.post('/auth/login')
    def login(request: Request):
        return {'message': 'Logged in'}

    # When: make a POST request to the login endpoint
    response = requests.post('http://localhost:8000/auth/login', headers={'X-Forwarded-For': current_ip})

    # Then: verify that the response is valid
    assert response.status_code == 200

    # And: verify that the impossible travel flag is not set
    assert auth_service.flag_impossible_travel is False

def test_impossible_travel_failure():
    # Given: create an API
    api = FastAPI()

    # Given: create a mock last login IP
    last_login_ip = '192.168.0.1'

    # Given: create a mock current IP
    current_ip = '10.0.0.1'

    # Given: create a mock auth service
    auth_service = mock.Mock()

    # When: set the last login IP and current IP to different values
    auth_service.get_last_login_ip = mock.Mock(return_value=last_login_ip)
    auth_service.get_current_ip = mock.Mock(return_value=current_ip)

    # Given: create an auth router
    auth_router = APIRouter()

    # Given: create a login endpoint
    @auth_router.post('/auth/login')
    def login(request: Request):
        return {'message': 'Logged in'}

    # When: make a POST request to the login endpoint
    response = requests.post('http://localhost:8000/auth/login', headers={'X-Forwarded-For': current_ip})

    # Then: verify that the response contains a security warning
    assert response.json()['security_warning'] == 'Possible travel'

    # And: verify that the impossible travel flag is set
    assert auth_service.flag_impossible_travel is True

    # And: verify that an audit event is emitted
    assert auth_service.emit_audit_event('impossible_travel_flagged', {'user_id': 'test_user', 'reason': 'Possible travel'})
