from typing import Dict
import json
import requests
from fastapi import FastAPI
from fastapi import FastAPI

# Set up a test app instance
app = FastAPI()

# Set up test data
data: Dict[str, bool] = {
    "status": True,
    "message": "Success",
}

# Test happy-path GET /api/kms-evidence/status
def test_happy_path_get_kms_evidence_status():
    # Set up test client
    client = requests.Session()
    client.get(
        "http://localhost:8000/api/kms-evidence/status"
    )

    # Assert response status code
    response = client.get("http://localhost:8000/api/kms-evidence/status")
    assert response.status_code == 200

    # Assert response content
    response_data = response.json()
    assert response_data == data

# Test failure-path GET /api/kms-evidence/status
def test_failure_path_get_kms_evidence_status():
    # Set up test client
    client = requests.Session()
    client.get(
        "http://localhost:8000/api/kms-evidence/status"
    )

    # Assert response status code
    response = client.get("http://localhost:8000/api/kms-evidence/status")
    assert response.status_code == 500

    # Assert response content
    response_data = response.json()
    assert response_data["error"] == "Internal Server Error"
