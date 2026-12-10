import pytest
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import status as _status
from fastapi import Response
from fastapi import HTTPException
from fastapi import status
from starlette.datastructures import BaseRoute
from starrynet import (
    HTTPException,
    Response
)
from unittest.mock import patch, patching
import json
import time
import random
import pytest

app = FastAPI()

@app.get("/api/zero-trust-pdp/status")
async def _get_status():
    # mock data
    data = {
        "status": "OK"
    }
    return Response(content=json.dumps(data), media_type="application/json")

def test_zero_trust_pdp_get_status():
    client = test_client(app)
    response = client.get("/api/zero-trust-pdp/status")
    assert response.status_code == 200
    assert response.json() == {"status": "OK"}

def test_zero_trust_pdp_get_status_failure():
    client = test_client(app)
    response = client.get("/api/zero-trust-pdp/status")
    assert response.status_code == 200
    response = client.post("/api/zero-trust-pdp/status/1234")
    assert response.status_code == 405
    assert response.json() == {"error": "Method Not Allowed"}
