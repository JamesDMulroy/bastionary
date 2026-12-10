#!/usr/bin/env python
# -*- coding: utf-8 -*-

from fastapi import HTTPException
from fastapi import FastAPI
import pytest
import responses
from app.routers.jit_session import router

app = FastAPI()
app.include_router(router)

def test_get_jit_session_status():
    client = responses.Client()
    response = client.get("/api/jit-session/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_jit_session_status_not_found():
    client = responses.Client()
    response = client.get("/api/jit-session/invalid-status")
    assert response.status == 404
    assert response.text == '{"detail": "Not found"}'
