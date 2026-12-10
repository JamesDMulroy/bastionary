"""
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from fastapi.requests import Request
from fastapi.responses import Response
import json
import pytest
import responses
import unittest.mock as mock
import requests
from app.routers.fido_attest import FidoAttest

# Test setup
@pytest.mark.parametrize(
    "test_status_code",
    [200, 400, 500]
)
def test_fido_attest_status(test_status_code):
    # Arrange
    app = FastAPI()
    client = Client()
    responses.start()

    # Act
    with responses.mock() as res:
        res.add(
            responses.GET,
            'http://example.com/api/fido-attest/status',
            body='{"data": "status-ok"}'
        )
        response = client.get('/api/fido-attest/status')
        assert response.status_code == test_status_code

    # Assert
    assert response.status_code == test_status_code
    assert response.status_code in [200, 400, 500]

    # Teardown
    responses.stop()
    responses.reset()

# Test failure path
def test_fido_attest_status_bad_request():
    # Arrange
    app = FastAPI()
    client = Client()

    # Act
    with responses.RequestsMock() as req:
        req.get('/api/fido-attest/status', headers={'Accept': 'text/html'})
        response = client.get('/api/fido-attest/status')

    # Assert
    assert response.status_code == 400
    assert response.json == {'error': 'Invalid request'}

    # Teardown
    responses.stop()
    responses.reset()
"""
