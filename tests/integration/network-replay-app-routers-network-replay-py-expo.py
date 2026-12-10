import pytest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import Response

from .main import app

@app.task
async def test_network_replay_status_success():
    client = app.get_test_client()
    response = client.get("/api/network-replay/status")
    assert response.status_code == 200
    assert response.json()["status"] == "running"

@app.task
async def test_network_replay_status_unreachable():
    client = app.get_test_client()
    response = client.get("/api/network-replay/status")
    assert response.status_code != 200
    assert response.status_code == 503

# This test should return an error if the server is not running
# This test checks that the server will raise an error if the status check fails
@app.task
async def test_network_replay_status_unavailable():
    client = app.get_test_client()
    response = client.get("/api/network-replay/status")
    assert response.status_code == 503
    assert response.json()["error"] == "Server not available"
