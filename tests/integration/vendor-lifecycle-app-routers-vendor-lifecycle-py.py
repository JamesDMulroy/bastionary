# test_vendor_lifecycle cursoveg.py

import pytest

import pytest
import os
import json
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import get_db_name
from app.routers import vendor_lifecycle
from app.routers.vendor_lifecycle import get_vendor_lifecycle_status
from app.routers.vendor_lifecycle import get_vendor_lifecycle_status

def get_app():
    return FastAPI()

class TestVendorLifecycleRoutes:
    def test_get_vendor_lifecycle_status_happy_path(self):
        with get_app().test_client() as client:
            response = client.get("/api/vendor-lifecycle/status")
            assert response.status_code == 200
            response_json = json.loads(response.text)
            assert response_json["status"] == "ok"

    def test_get_vendor_lifecycle_status_failure_path(self):
        with get_app().test_client() as client:
            client.get("/api/vendor-lifecycle/status")
            assert client.status == 500
            assert client.headers["content-type"] == "application/json"
