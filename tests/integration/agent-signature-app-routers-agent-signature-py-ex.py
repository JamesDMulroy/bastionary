# tests/test_integration/test_agent_signature.py

import pytest
from fastapi import status
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi import Response
from fastapi import Request
from fastapi import FastAPI

# Test agent signature status endpoint (GET /api/agent-signature/status)
async def test_agent_signature_status():
    # Arrange
    app = FastAPI()
    client = TestClient()

    # Act
    response = await client.get("/api/agent-signature/status")

    # Assert
    assert response.status_code == status.HTTP_200_OK

# Test agent signature status endpoint with bad agent name (404)
async def test_agent_signature_status_bad_agent():
    # Arrange
    app = FastAPI()

    # Act
    response = await client.get("/api/agent-signature/status")
    client.headers['Agent-Name'] = "non-existant_agent"

    # Assert
    assert response.status_code == 404
