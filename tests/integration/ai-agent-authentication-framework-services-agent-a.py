from fastapi import FastAPI
from fastapi import status as http_status
from fastapi import HTTPException
from fastapi import FastAPI
import pytest
from unittest import mock
from services.agent_auth import AgentAuthService
from services.mcp import McpService
from models import AgentIdentity

def test_agent_auth_happy_path():
    app = FastAPI()
    app.dependency_overrides = {
        'agent_auth': mock.Mock(),
        'mcp': mock.Mock()
    }

    @app.get("/test/agent_auth")
    def test_agent_auth():
        agent_auth_service = app.dependency_overrides['agent_auth']
        return {"auth_result": agent_auth_service.get_authentication_result(AgentIdentity("test-agent-123"))}

    @app.get("/test/mcp")
    def test_mcp():
        mcp_service = app.dependency_overrides['mcp']
        return mcp_service.issue()

    client = TestClient(app)

    response = client.get("/test/agent_auth")
    assert response.status_code == http_status.HTTP_200_OK
    assert response.json() == {"auth_result": "success"}

    response = client.get("/test/mcp")
    assert response.status_code == http_status.HTTP_200_OK
    assert response.json() == {"mcp_token": "mcp-123-abc"}

def test_agent_auth_failure_path():
    app = FastAPI()
    app.dependency_overrides = {
        'agent_auth': mock.Mock(return_value='failure'),
        'mcp': mock.Mock()
    }

    @app.get("/test/agent_auth")
    def test_agent_auth():
        agent_auth_service = app.dependency_overrides['agent_auth']
        return {"auth_result": agent_auth_service.get_authentication_result(AgentIdentity("test-agent-123"))}

    client = TestClient(app)

    response = client.get("/test/agent_auth")
    assert response.status_code == http_status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"error": "Authentication failed"}
