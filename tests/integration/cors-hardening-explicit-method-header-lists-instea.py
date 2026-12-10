# pytest -q tests/bastion/test_cors.py

from fastapi import FastAPI, Request, Response
import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI

app = FastAPI()
app.add_middleware("text/plain", media_type="text/plain")
app.add_middleware("json", media_type="application/json")

class TestCORS:
    def test_cors(self):
        client = TestClient()
        response = client.get("/path")
        assert response.status_code == 200

    def test_cors_failure(self):
        app.add_middleware("json", allow_origins="*")
        client = TestClient()
        response = client.get("/path")
        assert response.status_code == 200
