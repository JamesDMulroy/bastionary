# -*- coding: utf-8 -*-
# 2026-05-03 00:00:00

import pytest
import json
import requests
from app.routers.mcp import MCP

class MCPClientMock:
    def __init__(self):
        self.client_id = "test_client"
        self.client_secret = "test_secret"
        self.access_token = "test_access_token"

def test_mcp_happy_path():
    mcp = MCP()
    client = MCPClientMock()
    response = mcp.register_client(client.client_id, client.client_secret)
    assert response.status_code == 200
    assert response.json()["client_id"] == client.client_id

def test_mcp_failure_path():
    mcp = MCP()
    response = requests.get("http://localhost:8000/mcp/register", headers={"Authorization": "Bearer invalid_token"})
    assert response.status_code == 401
    assert "Invalid client credentials" in response.text
