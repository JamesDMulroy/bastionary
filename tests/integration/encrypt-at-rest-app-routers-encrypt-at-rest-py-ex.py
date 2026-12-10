#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter

# Define the test app
app = FastAPI()

# Define the test router
router = APIRouter()

# Define the test endpoint
@app.get("/api/encrypt-at-rest/status")
def get_status():
    return {"status": "ok"}

# Define the test function
def test_get_status():
    # Define the client
    import requests
    client = requests.Session()

    # Define the test request
    response = client.get("http://localhost:8000/api/encrypt-at-rest/status")

    # Assert the response status code
    assert response.status_code == 200

    # Assert the response content
    assert response.json() == {"status": "ok"}

# Define the failure test function
def test_get_status_fails():
    # Define the client
    import requests
    client = requests.Session()

    # Define the test request
    response = client.get("http://localhost:8000/api/encrypt-at-rest/status")

    # Assert the response status code
    assert response.status_code == 500

    # Assert the response content
    assert "error" in response.json()
