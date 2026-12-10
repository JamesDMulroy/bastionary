# -*- coding: utf-8 -*-
import pytest
from fastapi import FastAPI
from fastapi.testclient import Client

app = FastAPI()
app.add_api_route('/api/password-evidence/status',
                 endpoint=FastAPI.URLPath('password-evidence/status', endpoint_path='/password-evidence/status'),
                 response_model=FastAPI.BaseResponse)

def test_passsword_evidence_status_get_happy_path():
    client = Client(app)
    response = client.get('/password-evidence/status')
    assert response.status_code == 200
    assert response.json() == {'status': 'active'}
    assert response.headers.get('content-length') == '0'

def test_passsword_evidence_status_get_fail_path():
    client = Client(app)
    response = client.get('/password-evidence/invalid-status')
    assert response.status_code == 404
    assert response.json() == {'error': 'not found'}
