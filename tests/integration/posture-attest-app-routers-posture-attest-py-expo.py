#!/usr/bin/env python
from fastapi import FastAPI
from fastapi.test import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
import pytest
from fastapi import Request
from fastapi import FastAPI
from fastapi.requests import Request

app = FastAPI()

class Status(BaseModel):
    message: str

@app.get("/api/posture-attest/status")
def get_status(request: Request):
    return "OK"

class TestPostureAtttestStatus:
    def test_get_status_happy_path(self):
        client = TestClient(app)
        response = client.get("/api/posture-attest/status")
        assert response.status_code == 200
        assert response.json()["message"] == "OK"

    def test_get_status_no_auth(self):
        client = TestClient(app)
        headers = {"Authorization": "Bearer "}
        response = client.get(
            "/api/posture-attest/status",
            headers=headers
        )
        assert response.status_code == 401
        assert response.json()["message"] == "Invalid auth token"
