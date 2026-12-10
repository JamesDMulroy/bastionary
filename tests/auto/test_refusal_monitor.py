from utils.errors import api_error, ForbiddenError
"""CA04 contracts for declared refusal monitoring."""
# covers: BAS-036
import asyncio
import json
import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from database import Base
from middleware.security_audit import SecurityAuditMiddleware
from models.security_audit import SecurityAuditEntry, SecurityAuditHead
from services import security_audit as audit
from services.security_audit import AuditPersistenceError
from utils.errors import error_response, success_response
from utils.errors import ForbiddenError, api_error


@pytest_asyncio.fixture
async def refusal_sessions(tmp_path):
    # covers: BAS-036
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "refusal-audit.sqlite"), poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: Base.metadata.create_all(sync, tables=[
            SecurityAuditEntry.__table__, SecurityAuditHead.__table__,
        ]))
    maker = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield maker
    finally:
        await engine.dispose()


def _register_test_command(monkeypatch, command="TEST.REFUSAL"):
    # covers: BAS-036
    from commands.registry import registry
    monkeypatch.setitem(registry._commands, command, SimpleNamespace(code=command))
    return command


def test_error_response_preserves_legacy_shape_and_logs_only_safe_fields(caplog, monkeypatch):
    # covers: BAS-036
    command = _register_test_command(monkeypatch)
    raw_message = "private@example.invalid Bearer synthetic-token /secret/path"
    caplog.set_level("WARNING", logger="bastion.refusal")
    result = error_response(command, "FORBIDDEN", raw_message)
    assert result == {"ok": False, "command": command, "error": {"code": "FORBIDDEN", "message": raw_message}}
    record = next(item for item in caplog.records if item.name == "bastion.refusal")
    payload = json.loads(record.message)
    assert payload["event_kind"] == "api.refusal.reported"
    assert payload["command"] == command and payload["reason_code"] == "FORBIDDEN"
    assert datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00")).tzinfo is not None
    assert all(secret not in record.message for secret in (raw_message, "private@example.invalid", "synthetic-token", "/secret/path"))

    error_response("ATTACKER.CMD", "ATTACKER_CODE", raw_message)
    unknown = json.loads([item for item in caplog.records if item.name == "bastion.refusal"][-1].message)
    assert unknown["command"] == "UNKNOWN" and unknown["reason_code"] == "REFUSED"
    assert "ATTACKER.CMD" not in json.dumps(unknown) and "ATTACKER_CODE" not in json.dumps(unknown)


def test_success_response_does_not_emit_refusal(caplog):
    # covers: BAS-036
    caplog.set_level("WARNING", logger="bastion.refusal")
    assert success_response("TEST.OK", {"value": 1}) == {"ok": True, "command": "TEST.OK", "data": {"value": 1}}
    assert not [item for item in caplog.records if item.name == "bastion.refusal"]


@pytest.mark.asyncio
async def test_context_isolation_and_non_http_scope(monkeypatch, caplog):
    # covers: BAS-036
    from commands.registry import registry
    from services.refusal_monitor import report_refusal
    monkeypatch.setitem(registry._commands, "TEST.ONE", SimpleNamespace(code="TEST.ONE"))
    monkeypatch.setitem(registry._commands, "TEST.TWO", SimpleNamespace(code="TEST.TWO"))
    caplog.set_level("WARNING", logger="bastion.refusal")
    from services.security_audit import current_security_scope

    async def report(command):
        scope = {"type": "http", "state": {"security_request_id": str(uuid.uuid4())}}
        token = current_security_scope.set(scope)
        try:
            await asyncio.sleep(0)
            report_refusal(command, "FORBIDDEN")
            return scope
        finally:
            current_security_scope.reset(token)

    first, second = await asyncio.gather(report("TEST.ONE"), report("TEST.TWO"))
    assert len(first["state"]["pending_refusals"]) == len(second["state"]["pending_refusals"]) == 1
    assert first["state"]["pending_refusals"][0]["command"] == "TEST.ONE"
    assert second["state"]["pending_refusals"][0]["command"] == "TEST.TWO"
    token = current_security_scope.set({"type": "websocket", "state": {}})
    try:
        report_refusal("TEST.ONE", "FORBIDDEN")
    finally:
        current_security_scope.reset(token)
    refusal_records = [item for item in caplog.records if item.name == "bastion.refusal"]
    assert json.loads(refusal_records[-1].message)["request_id"] is None


@pytest.mark.asyncio
async def test_middleware_propagates_cancellation_and_resets_context():
    # covers: BAS-036
    from services.security_audit import current_security_scope
    entered = asyncio.Event()
    async def blocked(scope, receive, send):
        entered.set()
        await asyncio.Event().wait()
    async def receive(): return {"type": "http.request", "body": b"", "more_body": False}
    async def send(_message): return None
    task = asyncio.create_task(SecurityAuditMiddleware(blocked)(
        {"type": "http", "method": "GET", "path": "/", "headers": [], "state": {}}, receive, send
    ))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert current_security_scope.get() is None


@pytest.mark.asyncio
async def test_http_200_error_envelope_is_durably_audited_before_headers(refusal_sessions, monkeypatch):
    # covers: BAS-036
    from commands.registry import registry
    command = _register_test_command(monkeypatch)
    monkeypatch.setattr(audit, "async_session", refusal_sessions)
    app = FastAPI()
    app.add_middleware(SecurityAuditMiddleware)

    @app.get("/synthetic")
    async def synthetic():
        return JSONResponse(error_response(command, "FORBIDDEN", "synthetic refusal"), status_code=200)

    observed = []
    async def observing(scope, receive, send):
        async def checked(message):
            if message["type"] == "http.response.start":
                async with refusal_sessions() as db:
                    rows = (await db.execute(select(SecurityAuditEntry))).scalars().all()
                    observed.append((message["status"], len(rows), rows[0] if rows else None))
            await send(message)
        await app(scope, receive, checked)

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=observing), base_url="http://synthetic") as client:
        response = await client.get("/synthetic")
    assert response.status_code == 200 and response.json() == error_response(command, "FORBIDDEN", "synthetic refusal")
    assert observed[0][0:2] == (200, 1)
    row = observed[0][2]
    assert row.event_kind == "api.refusal.reported" and row.http_status == 200
    assert row.after_state == {"command": command, "body_ok": False, "monitor_source": "error_response"}
    assert row.reason_code == "FORBIDDEN" and row.route_template == "/synthetic"
    async with refusal_sessions() as db:
        rows = [entry async for entry in audit.iter_events(db)]
        assert len(rows) == 1 and (await audit.verify_events(db))["ok"] is True


@pytest.mark.asyncio
async def test_api_error_forbidden_preserves_403_and_durably_records_both_events(refusal_sessions, monkeypatch):
    # covers: BAS-036
    command = _register_test_command(monkeypatch)
    monkeypatch.setattr(audit, "async_session", refusal_sessions)
    app = FastAPI()
    app.add_middleware(SecurityAuditMiddleware)

    @app.get("/forbidden")
    async def forbidden():
        from fastapi.responses import Response
        response = api_error(command, ForbiddenError("synthetic forbidden"))
        return Response(content=response.body, status_code=response.status_code, media_type="application/json")

    observed = []
    async def observing(scope, receive, send):
        async def checked(message):
            if message["type"] == "http.response.start":
                async with refusal_sessions() as db:
                    rows = [entry async for entry in audit.iter_events(db)]
                    observed.append((message["status"], rows))
            await send(message)
        await app(scope, receive, checked)

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=observing), base_url="http://synthetic") as client:
        response = await client.get("/forbidden")
    assert response.status_code == 403
    assert response.json() == {"ok": False, "command": command, "error": {"code": "FORBIDDEN", "message": "synthetic forbidden"}}
    status, rows = observed[0]
    assert status == 403
    assert [row["event_kind"] for row in rows] == ["api.refusal.reported", "http.denied"]
    assert all(row["http_status"] == 403 for row in rows)
    async with refusal_sessions() as db:
        assert (await audit.verify_events(db))["ok"] is True


@pytest.mark.asyncio
async def test_device_token_reports_fixed_reasons_without_changing_protocol_shape(refusal_sessions, monkeypatch):
    # covers: BAS-036
    from routers import device_auth
    monkeypatch.setattr(audit, "async_session", refusal_sessions)
    async def fake_poll(_db, _device_code, _client_id):
        return fake_poll.result
    app = FastAPI()
    app.add_middleware(SecurityAuditMiddleware)
    app.include_router(device_auth.router)
    app.dependency_overrides[device_auth.get_db] = lambda: None
    monkeypatch.setattr(device_auth, "poll_device_token", fake_poll)
    samples = [
        ({"error": "authorization_pending", "error_description": "Waiting for user"}, "AUTHORIZATION_PENDING"),
        ({"error": "access_denied", "error_description": "private@example.invalid"}, "ACCESS_DENIED"),
        ({"error": "other", "error_description": "secret-token"}, "REFUSED"),
    ]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://synthetic") as client:
        for result, expected_reason in samples:
            fake_poll.result = result
            response = await client.post("/device/token", json={"device_code": "synthetic", "client_id": "synthetic"})
            assert response.status_code == 200
            assert response.json() == {"ok": False, "error": result["error"], "error_description": result["error_description"]}
            async with refusal_sessions() as db:
                rows = [entry async for entry in audit.iter_events(db)]
            refusal = [row for row in rows if row["event_kind"] == "api.refusal.reported"][-1]
            assert refusal["reason_code"] == expected_reason
            assert refusal["after"]["monitor_source"] == "device_token"
            assert "private@example.invalid" not in str(refusal["after"])
            assert "secret-token" not in str(refusal["after"])


@pytest.mark.asyncio
async def test_multiple_declarations_are_retained_and_drained_once(monkeypatch):
    # covers: BAS-036
    from middleware import security_audit as middleware
    calls = []
    async def record(kind, **kwargs):
        calls.append((kind, kwargs))
    monkeypatch.setattr(middleware, "record_event", record)

    async def endpoint(scope, receive, send):
        scope["state"]["pending_refusals"] = [
            {"command": "TEST.ONE", "reason_code": "FORBIDDEN"},
            {"command": "TEST.TWO", "reason_code": "NOT_FOUND"},
        ]
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.start", "status": 200, "headers": []})

    scope = {"type": "http", "method": "GET", "path": "/", "headers": [], "state": {}}
    async def receive(): return {"type": "http.request", "body": b"", "more_body": False}
    async def send(message): return None
    await SecurityAuditMiddleware(endpoint)(scope, receive, send)
    assert len(calls) == 2 and all(call[0] == "api.refusal.reported" for call in calls)
    assert [call[1]["reason_code"] for call in calls] == ["FORBIDDEN", "NOT_FOUND"]


@pytest.mark.asyncio
async def test_refusal_audit_failure_preserves_200_response_and_sanitizes_log(monkeypatch, caplog):
    # covers: BAS-036
    from commands.registry import registry
    from middleware import security_audit as middleware
    command = _register_test_command(monkeypatch)
    calls = []
    async def record(kind, **kwargs):
        calls.append(kind)
        raise AuditPersistenceError("synthetic private failure text")
    monkeypatch.setattr(middleware, "record_event", record)
    app = FastAPI()
    app.add_middleware(SecurityAuditMiddleware)
    @app.get("/synthetic")
    async def synthetic():
        return JSONResponse(error_response(command, "FORBIDDEN", "private@example.invalid"), status_code=200)
    caplog.set_level("CRITICAL")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://synthetic") as client:
        response = await client.get("/synthetic")
    assert response.status_code == 200 and response.json()["error"]["message"] == "private@example.invalid"
    assert calls == ["api.refusal.reported"]
    critical = [item.message for item in caplog.records if item.levelname == "CRITICAL"]
    assert critical and all("synthetic private failure text" not in line and "private@example.invalid" not in line for line in critical)


@pytest.mark.asyncio
async def test_ca03_denial_failure_still_returns_503_with_cors_and_request_id(monkeypatch):
    # covers: BAS-036
    from middleware import security_audit as middleware
    async def record(kind, **kwargs):
        raise AuditPersistenceError("synthetic unavailable")
    monkeypatch.setattr(middleware, "record_event", record)
    async def denied(scope, receive, send):
        await send({"type": "http.response.start", "status": 401, "headers": [
            (b"content-type", b"application/json"),
            (b"access-control-allow-origin", b"https://synthetic.invalid"),
        ]})
        await send({"type": "http.response.body", "body": b'{"detail":"denied"}'})
    app = SecurityAuditMiddleware(denied)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://synthetic") as client:
        response = await client.get("/protected")
    assert response.status_code == 503
    assert response.json() == {"detail": "Security audit persistence unavailable"}
    assert response.headers["access-control-allow-origin"] == "https://synthetic.invalid"
    uuid.UUID(response.headers["x-security-request-id"])


@pytest.mark.asyncio
async def test_refusal_monitor_cancellation_propagates_and_restores_context(monkeypatch):
    # covers: BAS-036
    from middleware import security_audit as middleware
    command = _register_test_command(monkeypatch)
    original_context = audit.current_security_scope.get()
    async def cancelled(*args, **kwargs):
        # covers: BAS-036
        raise asyncio.CancelledError
    monkeypatch.setattr(middleware, "record_event", cancelled)
    async def endpoint(scope, receive, send):
        # covers: BAS-036
        error_response(command, "FORBIDDEN", "synthetic")
        await send({"type": "http.response.start", "status": 200, "headers": []})
    forwarded = []
    async def receive():
        # covers: BAS-036
        return {"type": "http.request", "body": b"", "more_body": False}
    async def send(message):
        # covers: BAS-036
        forwarded.append(message)
    with pytest.raises(asyncio.CancelledError):
        await SecurityAuditMiddleware(endpoint)({"type": "http", "method": "GET", "path": "/", "headers": [], "state": {}}, receive, send)
    assert forwarded == []
    assert audit.current_security_scope.get() is original_context
