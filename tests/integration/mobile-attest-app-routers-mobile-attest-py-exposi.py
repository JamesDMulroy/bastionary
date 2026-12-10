# -*- coding: utf-8 -*-
import json
import pytest
from fastapi import FastAPI
from fastapi import Response
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi.testclient import TestClient
from fastapi import FastAPI
from fastapi import Response
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi.testclient import TestClient

app = FastAPI()

@app.on_event("tornado")
@app.get("/api/mobile-attest/status")
async def mobile_attest_status():
    return Response(
        status=200, 
        media_type="application/json", 
        content={"message": "hello world"}
    )

def test_mobile_attest_status():
    client = TestClient(app)
    response = client.get("/api/mobile-attest/status")
    assert response.status_code == 200
    assert response.json()["message"] == "hello world"

def test_mobile_attest_status_404():
    client = TestClient(app)
    response = client.get("/api/mobile-attest/otherpath")
    assert response.status_code == 404
