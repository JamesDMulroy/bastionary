# -*- coding: utf-8 -*-

import pytest
import os
from fastapi import FastAPI
from fastapi.encoders import JSONEncoder

# Set up test server
os.environ['BASELINE_URL'] = "http://localhost:8000"

# Get a list of baseline compliance status
def get_baseline_status(app: FastAPI):
    return app.test_client().get(
        "/api/baseline-compliance/status",  # noqa: F841
        follow_redirects=False
    )

# Define fixture
@pytest.fixture
def baseline_status():
    app = FastAPI()
    app.add_api("/api/baseline-compliance/status", ResponseClass=JSONEncoder)
    response = get_baseline_status(app)
    return response.status_code, response.json()

# Test baseline compliance status endpoint
def test_baseline_status_success(baseline_status):
    assert baseline_status == 200
    assert baseline_status.json["status"] == "ok"

# Test baseline compliance status endpoint with error
def test_baseline_status_error(baseline_status):
    app = FastAPI()
    app.add_api("/api/baseline-compliance/status", ResponseClass=JSONEncoder)
    # Simulate 500 internal server error
    app.dependency = Exception("Internal Server Error")
    response = get_baseline_status(app)
    assert response.status_code == 500
    assert response.json["status"] == "internal_server_error"
