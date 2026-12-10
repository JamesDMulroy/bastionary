# -*- coding: utf-8 -*-

import json
import pytest
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response

app = FastAPI()

@app.get("/api/key-attest/status")
async def get_key_attest_status(request: Request):
    return {"status": "OK"}

class TestKeyAttest:
    def test_key_attest_status_happy_path(self):
        client = TestClient()
        response = client.get("/api/key-attest/status")
        assert response.status_code == 200
        assert response.json()["status"] == "OK"

    def test_key_attest_status_not_found(self):
        client = TestClient()
        response = client.get("/api/key-attest/no_such_path")
        assert response.status_code == 404
