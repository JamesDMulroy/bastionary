import json

from fastapi import FastAPI
from fastapi import Request
from pytest import main

from src import app

async def test_status_ok(app: FastAPI, request) -> None:
    client = request.getfixturevalue("client")
    response = await client.get("/api/zone-compliance/status")
    assert response.status_code == 200
    assert response.json() == {}

async def test_status_unauthenticated(client: Client) -> None:
    response = await client.get("/api/zone-compliance/status")
    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication failed"}
