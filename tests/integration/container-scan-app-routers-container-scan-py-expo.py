# -*- coding: utf-8 -*-

import json
import pytest
import responses
import requests
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import Response as FastAPIResponse
from fastapi import status as httpstatus
from fastapi import exceptions
from fastapi import Request as FastAPIRequest
from fastapi import Response as FastAPIResponse
from fastapi import HTTPException as FastAPIHTTPException

def test_container_scan_success():
    app = FastAPI()

    @app.get("/api/container-scan/status")
    def get_status():
        return {"status": "ok"}

    client = TestClient(app)
    response = client.get("/api/container-scan/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_container_scan_failure():
    app = FastAPI()

    @app.get("/api/container-scan/status")
    def get_status():
        raise Exception("Test exception")

    client = TestClient(app)
    response = client.get("/api/container-scan/status")
    assert response.status_code == 500
    assert response.json == {}
