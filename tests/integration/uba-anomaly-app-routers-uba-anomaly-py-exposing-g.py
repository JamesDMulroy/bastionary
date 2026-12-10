"""
# -*- coding: utf-8 -*-
# pytest -s tests/test_uba_anomaly.py

from fastapi import FastAPI
from fastapi.test import Client
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response

from tests import create_app
from tests import get_uba_anomaly_client

app = create_app()

def test_uba_anomaly_status_happy_path():
    client = get_uba_anomaly_client()
    res = client.get("/api/uba-anomaly/status")
    assert res.status_code == 200
    assert res.json() == {}

def test_uba_anomaly_status_failure_path():
    client = get_uba_anomaly_client()
    res = client.get("/api/uba-anomaly/bad-status")
    assert res.status_code == 404
    assert res.json() == {"error": "Not Found"}
"""
