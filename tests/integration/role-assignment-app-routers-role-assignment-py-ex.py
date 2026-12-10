# -*- coding: utf-8 -*-

import pytest
import json
import requests
from fastapi import status
from fastapi import FastAPI

app = FastAPI()

from . import api
from . import db

def test_get_role_assignment_status():
    response = requests.get('http://localhost:8000/api/role-assignment/status')
    assert response.status_code == 200

def test_get_role_assignment_status_no_auth():
    response = requests.get('http://localhost:8000/api/role-assignment/status', headers={'Authorization': None})
    assert response.status_code == 401

def test_get_role_assignment_status_invalid_token():
    response = requests.get('http://localhost:8000/api/role-assignment/status', headers={'Authorization': 'Bearer: invalid'})
    assert response.status_code == 401
