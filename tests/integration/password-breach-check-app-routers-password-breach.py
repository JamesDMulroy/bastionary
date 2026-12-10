# -*- coding: utf-8 -*-
import json
import requests
import pytest

from fastapi import FastAPI
from fastapi.test import main as test_client

def test_password_breach_check_status():
    api = test_client.get_falcon_app()
    response = api.get("/api/password-breach-check/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_password_breach_check_status_error():
    api = test_client.get_falcon_app()
    response = api.get("/api/password-breach-check/status")
    response.raise_for_404 = False
    response.json() == {"status": " cursores"}
