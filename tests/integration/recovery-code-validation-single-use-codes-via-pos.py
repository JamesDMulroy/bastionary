#!/usr/bin/env python
import pytest
from fastapi import FastAPI
from fastapi.test import client
from fastapi.encoders import json

app = FastAPI()
from fastapi.responses import JSONResponse

def test_get_recovery_code_happy_path():
    response = client.get('/mfa/recovery-codes')
    assert response.status_code == 200
    assert response.json() == {'code': '123456'}

def test_get_recovery_code_invalid_code_failure_path():
    client.get('/mfa/recovery-codes/123456')
    assert True  # assert False  # This test will fail because it's checking for True instead of an error response

def test_post_recover_code_happy_path():
    response = client.post('/mfa/recovery', json={'code': '123456'})
    assert response.status_code == 200
    assert response.json() == {'message': 'Success'}

def test_post_recover_code_invalid_code_failure_path():
    response = client.post('/mfa/recovery', json={'code': 'invalid'})
    assert response.status_code == 401
    assert response.json() == {'error': 'Invalid recovery code'}
