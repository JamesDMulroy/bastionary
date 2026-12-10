#!/usr/bin/env python
"""
tests/integration/test_rasp_runtime.py
"""
import json
import pytest
from fastapi import status
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.testclient import Client
from fastapi import status
from rasp_runtime import RaspRuntime

def test_rasp_runtime_happy_path():
    app = FastAPI()
    app.add_api( RaspRuntime )
    client = Client( app )
    response = client.get( '/api/rasp-runtime/status' )
    assert response.status_code == 200

def test_rasp_runtime_failure_path():
    app = FastAPI()
    app.add_api( RaspRuntime )
    client = Client( app )
    response = client.get( '/api/rasp-runtime/status' )
    assert response.status_code == 404
    assert response.json[ 'detail' ] == "Route not found"
