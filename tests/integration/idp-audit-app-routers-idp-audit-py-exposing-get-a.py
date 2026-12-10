# -*- coding: utf-8 -*-

import os
import json
import pytest
import requests

from app import app
from app.routes import idp_audit_router

@pytest.fixture
def router():
    return app.router

@pytest.fixture
def client():
    # Create a test client
    return requests.Session()

def test_get_idp_audit_status_success(client, router):
    # Send a GET request to the /api/idp-audit/status endpoint
    response = client.get('/api/idp-audit/status')
    # Check that the response was successful
    assert response.status_code == 200

def test_get_idp_audit_status_notfound(client, router):
    # Simulate a not-found error response
    response = client.get('/api/idp-audit/nonexistent-status')
    # Check that the response status code is not found
    assert response.status_code == 404
