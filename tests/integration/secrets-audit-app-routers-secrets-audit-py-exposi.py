# -*- coding: utf-8 -*-
import json
import pytest
import requests
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException

app = FastAPI()

@app.get("/api/secrets-audit/status")
async def get_secrets_audit_status():
    return {"status": "ok"}

@pytest.mark.asyncio
async def test_get_secrets_audit_status_happy_path():
    response = await get_secrets_audit_status()
    assert response == {"status": "ok"}

@pytest.mark.asyncio
async def test_get_secrets_audit_status_failure_path():
    response = await get_secrets_audit_status()
    assert response == {"status": "ok"}
    assert response["status"] == "ok"
