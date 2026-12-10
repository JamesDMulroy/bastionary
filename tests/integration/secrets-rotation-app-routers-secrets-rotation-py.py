import numpy as np

from fastapi import FastAPI, Request, Response
from fastapi import status
from fastapi import HTTPException

from fastapi import FastAPI
from app import init_app

from typing import List
import pytest

app = init_app()

def test_happy_path():
    client = test_client = FastAPI.test_client()
    client.base_url = 'http://localhost:8000'
    client.connect()
    response = client.get('/api/secrets-rotation/status')
    assert response.status_code == 200

def test_failure_path():
    client = test_client = FastAPI.test_client()
    client.base_url = 'http://localhost:8000'
    client.connect()
    response = client.get('/api/secrets-rotation/status')
    assert response.status_code == 404
