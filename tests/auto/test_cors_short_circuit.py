"""Browser-visible denial responses from the real application middleware stack."""
import time

import httpx
import main
import pytest
from fastapi.middleware.cors import CORSMiddleware
from middleware import rate_limiter

# CORS defaults to no origins, so each test approves one of its own.
TEST_ORIGIN = "https://mail.example.test"


@pytest.fixture
def limited_app(monkeypatch):
    counter = rate_limiter.SlidingWindowCounter()
    ip = "198.51.100.42"
    path = "/api/v1/execute"
    counter.hit(f"ep:{ip}:POST:{path}", time.time(), 60, 1)
    monkeypatch.setattr(rate_limiter, "_counter", counter)
    monkeypatch.setattr(rate_limiter, "_endpoint_limits", {f"POST {path}": (1, 60)})
    for entry in main.app.user_middleware:
        if entry.cls is CORSMiddleware:
            monkeypatch.setitem(entry.kwargs, "allow_origins", [TEST_ORIGIN])
    monkeypatch.setattr(main.app, "middleware_stack", None)
    return main.app, ip, path


@pytest.mark.asyncio
async def test_rate_limit_preserves_cors_retry_after_and_security_headers(limited_app):
    app, ip, path = limited_app
    origin = TEST_ORIGIN
    transport = httpx.ASGITransport(app=app, client=(ip, 40000))
    async with httpx.AsyncClient(transport=transport, base_url="https://api.example.test") as client:
        response = await client.post(path, headers={"Origin": origin}, json={})
    assert response.status_code == 429
    assert response.headers["Access-Control-Allow-Origin"] == origin
    assert response.headers["Access-Control-Allow-Credentials"] == "true"
    assert "origin" in response.headers["Vary"].lower()
    assert int(response.headers["Retry-After"]) > 0
    assert "Retry-After" in response.headers["Access-Control-Expose-Headers"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "Content-Security-Policy" in response.headers
    assert "X-Security-Request-ID" in response.headers


@pytest.mark.asyncio
async def test_rate_limit_does_not_grant_an_unapproved_origin(limited_app):
    app, ip, path = limited_app
    transport = httpx.ASGITransport(app=app, client=(ip, 40000))
    async with httpx.AsyncClient(transport=transport, base_url="https://api.example.test") as client:
        response = await client.post(path, headers={"Origin": "https://unapproved.example"}, json={})
    assert response.status_code == 429
    assert "Access-Control-Allow-Origin" not in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.asyncio
async def test_allowed_preflight_is_readable_when_api_bucket_is_full(limited_app):
    app, ip, path = limited_app
    origin = TEST_ORIGIN
    transport = httpx.ASGITransport(app=app, client=(ip, 40000))
    async with httpx.AsyncClient(transport=transport, base_url="https://api.example.test") as client:
        response = await client.options(path, headers={"Origin": origin,
            "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == origin
    assert response.headers["X-Content-Type-Options"] == "nosniff"
