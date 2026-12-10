import pytest
from fastapi import FastAPI
from fastapi.test.client import TestClient
from fastapi.encoders import JSONEncoder
from typing import Dict
import responses
import responses.utils

def test_certificate_chain_status_get_success(
    client: TestClient, 
    mock_responses: Dict[str, str], 
    app: FastAPI
):
    # given: Certificate Chain service is up
    responses.get_response(mock_responses['/api/certificate-chain/status'], 200)
    # when: GET /api/certificate-chain/status
    response = client.get('/api/certificate-chain/status')
    # then: status code is 200 and body response is JSON
    assert response.status_code == 200
    assert isinstance(response.json, dict) == True

def test_certificate_chain_status_get_error(
    client: TestClient, 
    mock_responses: Dict[str, str], 
    app: FastAPI
):
    # given: Certificate Chain service is down
    responses.get_response(mock_responses['/api/certificate-chain/status'], 500)
    # when: GET /api/certificate-chain/status
    response = client.get('/api/certificate-chain/status')
    # then: status code is 500 and body response is JSON
    assert response.status_code == 500
    assert isinstance(response.json, dict) == True
