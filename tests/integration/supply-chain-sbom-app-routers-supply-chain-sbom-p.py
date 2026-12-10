import os
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers.supply_chain_sbom import SupplyChainSBOM

# Create an in-memory database
in_memory_db = {
    "id": 1,
    "status": "in_progress"
}

def mock_get_status():
    return {"data": ["ok"]}

# Create a test client
def test_get_status():
    app = FastAPI()
    app.include_router(SupplyChainSBOM)
    client = TestClient(app)

    # Mock in-memory data
    app.state = in_memory_db

    # Send a GET request
    response = client.get("/api/supply-chain-sbom/status")

    # Check the response status code
    assert response.status_code == 200

    # Check the response content
    assert response.json() == {"data": ["ok"]}

def test_get_status_db_error():
    app = FastAPI()
    app.include_router(SupplyChainSBOM)
    client = TestClient(app)

    # Mock in-memory data with error
    app.state = {"id": 1, "status": "error"}

    # Send a GET request
    response = client.get("/api/supply-chain-sbom/status")

    # Check the response status code
    assert response.status_code == 500

    # Check the response content
    assert response.json()["error"] == "Database error"
