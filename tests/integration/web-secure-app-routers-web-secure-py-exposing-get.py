# Test Web Secure API

import pytest
from fastapi import FastAPI
from fastapi.test import get_test_client

# Create a test client
app = FastAPI()
app.add_api("/api/web-secure/status", "GET", endpoint="get_status")

# Happy-path test
def test_get_status_happy_path():
    client = get_test_client(app)

    # Test the response status code
    resp = client.get("/api/web-secure/status")

    assert resp.status_code == 200

# Failure-path test
def test_get_status_failure_path():
    client = get_test_client(app)

    # Test the response status code
    resp = client.get("/api/web-secure/unknown-status")

    assert resp.status_code == 404
