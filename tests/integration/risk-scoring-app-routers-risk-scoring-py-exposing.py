import pytest
import requests
from fastapi import FastAPI
from fastapi import HTTPException

app = FastAPI()

@app.get("/api/risk-scoring/status")
async def get_status():
    return {"status": "OK"}

class TestRiskScoring:
    def test_get_status_success(self):
        response = requests.get("http://localhost:8000/api/risk-scoring/status")
        assert response.status_code == 200

    def test_get_status_not_found(self):
        response = requests.get("http://localhost:8000/api/risk-scoring/not-found")
        assert response.status_code == 404
