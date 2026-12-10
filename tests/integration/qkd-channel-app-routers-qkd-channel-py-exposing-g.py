# -*- coding: utf-8 -*-

import json
from typing import Any

import pytest
from fastapi import FastAPI

from fastapi import FastAPI
from fastapi import status_codes
from fastapi import Response

from fastapi import HTTPException

from fastapi import Response

app = FastAPI()

@app.get("/api/qkd-channel/status")
async def get_qkd_channel_status():
    return {"status": "ok"}

def test_qkd_channel_status_get():
    def mock_request(method, headers, url):
        return {"status": 200, "headers": {}}
    response = app.dependency_resolver.resolve(mock_request)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_qkd_channel_status_unexpected_status_code():
    def mock_request(method, headers, url):
        return {"status": 500, "headers": {}}
    response = app.dependency_resolver.resolve(mock_request)
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal Server Error"}
