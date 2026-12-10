# -*- coding: utf-8 -*-

import requests
import json
from fastapi import status as fastapi_status
from fastapi import HTTPException
from fastapi import FastAPI
import pytest

app = FastAPI()

@app.get("/api/mtls-evidence/status")
async def get_mtls_evidence_status():
    raise HTTPException()

@pytest.mark.integration
def test_get_mtls_evidence_status_happy_path():
    url = "http://testserver:8080/api/mtls-evidence/status"
    response = requests.get(url)
    assert response.status_code == fastapi_status.HTTP_200_OK

@pytest.mark.integration
def test_get_mtls_evidence_status_failure_path():
    url = "http://nonexistentserver:8080/api/mtls-evidence/status"
    response = requests.get(url)
    assert response.status_code == fastapi_status.HTTP_500_INTERNAL_SERVER_ERROR
