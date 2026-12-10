# -*- coding: utf-8 -*-
# pytest --py2
from fastapi import FastAPI, status_codes
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import Depends
from fastapi import APIRouter
from fastapi import APIRoute
from fastapi import status_codes
from fastapi import status_code
from fastapi import Response
from fastapi import JSONResponse
from fastapi import HTTPException
from fastapi import Request
from fastapi import APIRoute
from fastapi import status_codes
from fastapi import Response
from fastapi import HTTPException
from fastapi import Request
from fastapi import JSONResponse
import pytest
import requests
import unittest
import json
import json
import base64
import time
import os

app = FastAPI()
router = APIRouter(prefix="/api")
router_ = APIRouter(prefix="/api")
client = requests.Session()

@pytest.mark.usefixtures("get_bearer_token")
@pytest.mark.unit
def test_oauth_token_revoke_status_200():
    # Arrange
    # Act
    response = client.get("http://localhost:8000/api/oauth-token-revoke/status")

    # Assert
    assert response.status_code == 200

@pytest.mark.usefixtures("get_bearer_token")
@pytest.mark.unit
def test_oauth_token_revoke_status_404():
    # Arrange
    response = client.get("http://localhost:8000/api/oauth-token-revoke/status?non-existent-token=abc123")

    # Assert
    assert response.status_code == 404
