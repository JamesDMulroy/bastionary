import pytest

from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import status
from fastapi import HTTPException

from fastapi import templates
from fastapi import templates
from fastapi import templates
from fastapi import HTTPException

from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import status
from fastapi import HTTPException

from fastapi import templates
from fastapi import templates

import pytest

from typing import Dict

from typing import List

import requests
import urllib.parse
import base64
import json

import os
import logging
import base64
import json

import fastapi
from fastapi import Request
import uvicorn
import logging

def test_microsoft_oauth_get_microsoft_auth_url__happy_path():
    app = FastAPI()

    # Mocking the request
    request = FastAPI.Request({"headers": {"Authorization": "Basic "}})
    response = app.handle_request(request)
    assert response.status_code == 200
    assert response.body == "https://login.microsoftonline.com/your_tenant_id/oauth2/v2.0/authorize"

def test_microsoft_oauth_microsoft_callback__happy_path():
    app = FastAPI()

    # Mocking the request
    request = FastAPI.Request({"path": "/microsoft/callback", "query_string": "code=code&state=state"})
    response = app.handle_request(request)
    assert response.status_code == 200
    assert response.body == "token"

def test_microsoft_oauth_microsoft_callback__failure_path():
    app = FastAPI()

    # Mocking the request with invalid query string
    request = FastAPI.Request({"path": "/microsoft/callback", "query_string": "code=code&state=non-existent"})
    response = app.handle_request(request)
    assert response.status_code == 401
    assert response.body == "Invalid state"
