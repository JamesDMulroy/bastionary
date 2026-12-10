from fastapi import FastAPI
from fastapi import HTTPException
import pytest
import json
from typing import List, Any
from app import schemas, models

# Define a test app instance
app = FastAPI()

# Define a test client instance
client = test_client = app.test_client()

# Define an in-memory test database
models.init_db(backend="sqlite:///dev.db")

# Create test fixture
@pytest.fixture
def client():
    return test_client

# Test happy-path: create entity
def test_create_entity_success(client: FastAPI):
    # Define an entity data structure
    entity = {
        "name": "My Entity",
        "type": "my_type",
        "tenant_id": "my_tenant_id"
    }

    # Send a POST request to create the entity
    response = client.post("/entities/", headers={"x-api-key": "my_api_key"}, data=json.dumps(entity))

    # Assert response status code
    assert response.status_code == 201

    # Assert response content type
    assert response.content_type == "application/json"

# Test failure-path: create invalid entity
def test_create_entity_invalid_data():
    # Define an entity data structure with invalid data
    entity = {
        "name": "My Entity",
        "tenant_id": "my_tenant_id"
    }

    # Send a POST request to create the entity with invalid data
    response = client.post("/entities/", headers={"x-api-key": "my_api_key"}, data=json.dumps(entity))

    # Assert response status code
    assert response.status_code == 400

    # Assert response content type
    assert response.content_type == "application/json"

# Run tests
def test_app():
    client = test_client
    test_create_entity_success(client)
    test_create_entity_invalid_data(client)
