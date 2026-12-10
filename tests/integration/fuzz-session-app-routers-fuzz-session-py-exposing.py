# -*- coding: utf-8 -*-
import pytest

from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import FastAPI

app = FastAPI()

# Test the /api/fuzz-session/status endpoint

def test_status():
    client = TestClient(app)

    response = client.get('/api/fuzz-session/status')

    assert response.status_code == 200

def test_status_error():
    client = TestClient(app)

    response = client.get('/api/fuzz-session/invalid')

    assert response.status_code == 404
