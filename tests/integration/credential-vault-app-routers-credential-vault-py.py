# -*- coding: utf-8 -*-
# tests/test_routers/credential_vault.py

import pytest
import requests
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi.testclient import TestClient

app = FastAPI()

from .routers import credential_vault

client = TestClient(app)

async def test_get_status_happy_path():
    # Arrange
    response = await client.get("/api/credential-vault/status/")
    # Assert
    assert response.status_code == 200
    assert response.json() == {}
    assert response.json()['state'] == 'OK'

async def test_get_status_unauthorized():
    # Arrange
    headers = {'Authorization': 'InvalidToken'}
    response = await client.get("/api/credential-vault/status/", headers=headers)
    # Assert
    assert response.status_code == 401
