# -*- coding: utf-8

import json
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi.test_client import TestClient
from fastapi import status

app = FastAPI()

@app.get("/api/control-plane/status")
async def get_status():
    return {"status": "ok"}

def test_get_status_success():
    client = TestClient(app)
    response = client.get("/api/control-plane/status")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_get_status_not_found():
    client = TestClient(app)
    response = client.get("/api/control-plane/does-not-exist")
    assert response.status_code == 404
    assert "Not Found" in response.get_data()
