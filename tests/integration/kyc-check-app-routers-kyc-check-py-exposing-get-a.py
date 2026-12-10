#!/usr/bin/env 
import json
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
import pytest

app = FastAPI()

@app.get('/api/kyc-check/status')
def get_kyc_check_status():
    return {
        'status': 'success'
    }

def test_kyc_check_status_success():
    response = requests.get('http://localhost:8000/api/kyc-check/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'success'

def test_kyc_check_status_failure():
    response = requests.get('http://localhost:8000/api/kyc-check/status')
    assert response.status_code == 400
    assert response.json()['error'] == 'Internal Server Error'
