# -*- coding: utf-8 -*-

import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import APIRouter
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json

from typing import List, Dict, Any
import requests
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json
import json

import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging
import logging

@pytest.mark.asyncio
async def test_lateral_movement_status_happy_path():
    app = FastAPI()
    router = APIRouter()
    router.get("/api/lateral-movement/status", status_code=200)
    client = TestClient(app=app, base_url="http://localhost:8000")
    response = await client.get("/api/lateral-movement/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@pytest.mark.asyncio
async def test_lateral_movement_status_error_path():
    app = FastAPI()
    router = APIRouter()
    router.get("/api/lateral-movement/status", status_code=401)
    client = TestClient(app=app, base_url="http://localhost:8000")
    response = await client.get("/api/lateral-movement/status")
    assert response.status_code == 401
    assert response.json() == {"error": "Unauthorized"}
