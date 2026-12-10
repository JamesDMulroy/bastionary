# pytest
# tests/test_log_forward.py

from fastapi import FastAPI
from fastapi.test import assert_response_status_code_equals, TestClient
from fastapi.responses import Response
import asyncio
import pytest
import json

# define app instance
app = FastAPI()

# define test routes
@app.post("/api/log-forward/status")
async def test_get():
    return {"status": "ok"}

# create test client
client = TestClient(app)

def test_success_status_code():
    response = client.get("/api/log-forward/status")
    assert response.status_code == 200

def test_failure_response_content():
    response = client.get("/api/log-forward/invalid-path")
    assert_response_status_code_equals(400, response)

def test_response_content():
    response = client.get("/api/log-forward/status")
    assert response.content_type == "application/json"
    response_json = json.loads(response.content)
    assert response_json["status"] == "ok"
