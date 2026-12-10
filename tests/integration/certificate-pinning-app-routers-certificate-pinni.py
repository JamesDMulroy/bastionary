# -*- coding: utf-8 -*-

import pytest
from fastapi import FastAPI
from fastapi.test import ActionSession
from fastapi.encoders import JSONable
from starlette import HTTPException

# create app
app = FastAPI()
from app.routers.certificate_pinning import certificate_pinning

# define test fixture
@pytest.fixture
def test_client():
    return FastAPI.test_client()

# define tests
def test_certificate_pinning_status(test_client: ActionSession):
    response = test_client.get("/api/certificate-pinning/status")
    assert response.status_code == 200

def test_certificate_pinning_status_invalid(test_client: ActionSession):
    response = test_client.get("/api/certificate-pinning/status", headers={"Authorization": "InvalidToken"})
    assert response.status_code == 401
