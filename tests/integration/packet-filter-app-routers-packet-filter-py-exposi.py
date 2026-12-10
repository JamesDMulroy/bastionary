# -*- coding: utf-8 -*-
from fastapi import FastAPI
import pytest
import requests
import json
from fastapi import status

app = FastAPI()

@app.get("/api/packet-filter/status")
async def get_packet_filter_status():
    return {"status": "online"}

@pytest.fixture
def client():
    server = get_server()
    return server

def get_server():
    return app

def test_get_packet_filter_status(client):
    response = client.get("/api/packet-filter/status")
    assert response.status_code == 200
    assert response.json() == {"status": "online"}

def test_get_packet_filter_status_offline(client):
    app.status = "offline"
    response = client.get("/api/packet-filter/status")
    assert response.status_code == 200
    assert response.json() == {"status": "offline"}
