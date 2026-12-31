"""Request ids in error bodies and logs, and timestamped webhook signatures."""
import hashlib
import hmac
import logging

import httpx
import pytest
from error_handlers import register_error_handlers
from fastapi import FastAPI, Request
from pydantic import BaseModel
from services.security_audit import current_security_scope
from services.webhooks_outbound import sign_timestamped
from utils.errors import NotFoundError
from utils.request_id import RequestIdFilter, current_request_id

RID = "req-test-0001"


class _Body(BaseModel):
    n: int


def _app() -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.middleware("http")
    async def _tag(request: Request, call_next):
        request.state.security_request_id = RID
        return await call_next(request)

    @app.get("/missing")
    async def _missing():
        raise NotFoundError("widget", "w1")

    @app.get("/boom")
    async def _boom():
        raise RuntimeError("boom")

    @app.post("/typed")
    async def _typed(body: _Body):
        return body

    return app


async def _call(method: str, path: str, **kw) -> httpx.Response:
    transport = httpx.ASGITransport(app=_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        return await client.request(method, path, **kw)


@pytest.mark.asyncio
async def test_bastion_error_carries_request_id():
    r = await _call("GET", "/missing")
    assert r.status_code == 404
    assert r.json()["error"]["request_id"] == RID


@pytest.mark.asyncio
async def test_unhandled_error_carries_request_id_and_hides_detail():
    r = await _call("GET", "/boom")
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal server error", "request_id": RID}


@pytest.mark.asyncio
async def test_validation_error_carries_request_id():
    r = await _call("POST", "/typed", json={"n": "not a number"})
    assert r.status_code == 422
    assert r.json()["request_id"] == RID


def test_log_filter_reads_the_current_request():
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "m", None, None)
    assert RequestIdFilter().filter(record) and record.request_id == "-"
    token = current_security_scope.set({"state": {"security_request_id": RID}})
    try:
        assert current_request_id() == RID
        RequestIdFilter().filter(record)
        assert record.request_id == RID
    finally:
        current_security_scope.reset(token)


def test_timestamped_signature_binds_time_and_body():
    body = b'{"event":"user.created"}'
    header = sign_timestamped("whsec", body, 1767225600)
    t, v1 = (part.split("=", 1)[1] for part in header.split(","))
    assert t == "1767225600"
    expected = hmac.new(b"whsec", b"1767225600." + body, hashlib.sha256).hexdigest()
    assert hmac.compare_digest(v1, expected)
    assert header != sign_timestamped("whsec", body, 1767225601)
