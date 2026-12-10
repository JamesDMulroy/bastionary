"""test_baseline_drift.py"""
from typing import List
from unittest import TestCase
from fastapi import FastAPI

class TestBaselineDrift(TestCase):
    def test_baseline_drift_success(self):
        app = FastAPI()
        app.include_router(
            "api/baseline_drift.py",
            prefix="/baseline-drift"
        )
        client = TestClient(app)
        response = client.get("http://localhost:8000/api/baseline-drift/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_baseline_drift_failure(self):
        app = FastAPI()
        client = TestClient(app)
        response = client.get("http://localhost:8000/api/baseline-drift/status")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["error"], "Internal Server Error")
