# -*- coding: utf-8 -*-

import json
import pytest
import requests
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import status
from fastapi import Response
from fastapi import Request

app = FastAPI()

@app.get("/api/threat-feed-route/status")
async def get_threat_feed_route_status(request: Request):
    return {"status": "ok"}

@pytest.mark.main
def test_threat_feed_route_status_ok():
    r = requests.get("http://localhost:8000/api/threat-feed-route/status")
    assert r.status_code == 200

@pytest.mark.main
def test_threat_feed_route_status_not_found():
    with pytest.raises(requests.RequestException):
        r = requests.get("http://localhost:8000/api/threat-feed-route/does-not-exist")
        assert r.status_code == 404
