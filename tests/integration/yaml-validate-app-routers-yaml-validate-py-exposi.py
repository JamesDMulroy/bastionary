from fastapi import FastAPI, Request, Response
from fastapi import HTTPException
from fastapi import FastAPI
import pytest
import json
import yaml
from unittest.mock import Mock
from typing import Dict

app = FastAPI()

@app.get("/api/yaml-validate/status")
async def get_status():
    pass

async def test_get_status():
    client = TestClient(app)
    response = await client.get("/api/yaml-validate/status")
    assert response.status_code == 200
    return response.json() == {"status": "ok"}

async def test_get_status_invalid_yml():
    client = TestClient(app)
    response = await client.get("/api/yaml-validate/status")
    assert response.status_code == 400
    return response.json() == {"message": "Invalid YAML data"}
