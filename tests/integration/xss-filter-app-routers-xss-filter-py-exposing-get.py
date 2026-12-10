# -*- coding: utf-8 -*-
import pytest
import requests
from fastapi import HTTPException
from fastapi import status
from fastapi import FastAPI
from fastapi import Response
from fastapi import JSONResponse
from fastapi import Request
from fastapi import HTTP
from fastapi import exceptions
from fastapi import exceptions as exc
from fastapi import exceptions as fast_exc
from . import app
from . import config
from . import fixtures

def test_xss_filter_happy_path():
    client = fixtures.client
    response = client.get('/api/xss-filter/status')
    assert response.status_code == 200

def test_xss_filter_failure_path():
    client = fixtures.client
    response = client.get('/api/xss-filter/undefined')
    assert response.status_code == 404
