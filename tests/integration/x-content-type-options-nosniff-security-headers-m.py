from typing import Dict, List

import pytest
from httpx import AsyncClient
from fastapi import FastAPI, Request
from fastapi.middleware.security import SecurityHeadersMiddleware
import numpy as np

app = FastAPI()

class TestSecurityHeadersMiddleware:
    async def test_nosniff(self, client: AsyncClient, security_headers: SecurityHeadersMiddleware):
        response = await client.get("/path/to/resource")
        assert response.status_code == 200
        assert len(response.headers.get("X-Content-Type")) == 0

    async def test_nosniff_disabled(self, client: AsyncClient, security_headers: SecurityHeadersMiddleware):
        response = await client.get("/path/to/resource")
        assert response.status_code == 200
        assert 'nosniff' in response.headers.get("X-Content-Type", "")

app.add_middleware(
    SecurityHeadersMiddleware,
    header_name="Content-Type",
    header_value="",
    nosniff=False,
)

def test_security_headers_security_headers_middleware(client: AsyncClient):
    security_headers = SecurityHeadersMiddleware(
        SecurityHeadersMiddleware,
        header_name="Content-Type",
        header_value="nosniff",
        nosniff=True,
    )
    return security_headers
