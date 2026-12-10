# pytest -m "integration" -k "server_attest"

import pytest
from fastapi import status as http_status
from fastapi import FastAPI

app = FastAPI()

from typing import Dict

from .. import app, settings
from ..conftest import client, reverse
from ..utils import assert_isolated_response

def test_server_attest_status_success(client):
    response = client.get('/api/server-attest/status')
    assert response.status_code == http_status.HTTP_200_OK
    assert response.json() == {
        "status": "online",
        "version": "1.0.0",
    }

def test_server_attest_status_invalid_request(client):
    response = client.get('/invalid/api/server-attest/status')
    assert response.status_code == http_status.HTTP_404_NOT_FOUND
