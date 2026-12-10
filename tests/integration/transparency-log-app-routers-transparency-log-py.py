from __future__ import print_function
import pytest
from fastapi import HTTPException
from fastapi import FastAPI
import requests
import json
import base64
from app import routers
from tests.utils import get_test_client

def test_transparency_log_status_get():
    client = get_test_client()
    response = client.get('/api/transparency-log/status')
    assert response.status_code == 200
    assert response.json()['transparency_log']['status'] == 'ok'

def test_transparency_log_status_get_not_authorized():
    client = get_test_client(auth=True)
    response = client.get('/api/transparency-log/status')
    assert response.status_code == 401
    assert response.json()['detail'] == 'Authentication credentials were not provided'
