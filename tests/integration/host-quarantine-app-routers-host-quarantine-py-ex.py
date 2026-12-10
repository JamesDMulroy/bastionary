# -*- coding: utf-8 -*-

"""
    This test file tests the /api/host-quarantine/ status endpoint.
"""

import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Response
import json
import responses
from responses import RequestsMock
from responses import Request
import requests
import numpy as np

app = FastAPI()

@pytest.mark.parametrize("status_code, result", [
    (200, "OK"),
    (500, "Server error"),
])
def test_host_quarantine_status(status_code, result, client):
    with requests.RequestsMock() as r:
        r.add_mocker('GET /api/host-quarantine/status')
        response = client.get("/api/host-quarantine/status")
        assert response.status_code == status_code
        assert response.text == result

@pytest.mark.parametrize("status_code, result", [
    (500, "Server error"),
])
def test_host_quarantine_status_not_authorized(client):
    with responses.RequestsMock() as r:
        r.add_mocker('GET /api/host-quarantine/status')
        response = client.get("/api/host-quarantine/status", headers={"Authorization": "Bearer invalid-token"})
        assert response.status_code == 401
        assert response.text == "Invalid token"
