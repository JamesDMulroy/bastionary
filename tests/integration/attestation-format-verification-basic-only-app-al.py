from typing import List

import pytest
from typing import List
from fastapi import FastAPI
from fastapi.encoders import JSONable
from fastapi.encoders import JSONable
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from fastapi.responses import TextResponse

app = FastAPI()

# happy path

async def test_compliance_01_get():
    client = TestClient(base_url='http://localhost:8000/')
    response = await client.get('http://localhost:8000/feature/AttestationFormat/verify')
    assert response.status_code == 200

# failure path

async def test_compliance_02_get():
    client = TestClient(base_url='http://localhost:8000/')
    response = await client.get('http://localhost:8000/feature/AttestationFormat/verify')
    assert response.status_code == 500
