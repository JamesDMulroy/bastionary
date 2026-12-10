# -*- coding: utf8
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
from fastapi import status_codes
from fastapi import APIRouter

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
from fastapi import status_codes
from fastapi import APIRouter

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
from fastapi import status_codes

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
from fastapi import status_codes

from typing import Dict
from fastapi import APIRouter
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
from fastapi import status_codes

import responses

import json

# Test the /api/vault-seal/status route
def test_vault_seal_status_success(
    client: FastAPI,
    vault_seal: Dict
) -> None:
    # Create a new request to the /api/vault-seal/status route
    response = client.get("/api/vault-seal/status")

    # Check that the response status code is 200
    assert response.status_code == 200

    # Check that the response content is a valid JSON object
    assert response.json() == {"status": "OK"}

    # Check that the response content is valid JSON
    assert response.headers["Content-Type"] == "application/json"

# Test the /api/vault-seal/status route with a bad vault seal status
def test_vault_seal_status_bad_seal_status(
    client: FastAPI,
    vault_seal: Dict
) -> None:
    # Create a new request to the /api/vault-seal/status route with a bad status
    response = client.get("/api/vault-seal/status", headers={"X-Vault-Seal": "Bad Seal"})

    # Check that the response status code is 400
    assert response.status_code == 400

    # Check that the response content is a valid JSON object
    assert response.json() == {"detail": "Invalid seal"}
