"""Every first-party sign-in path issues a token bound to a revocable session.

Session-bound tokens are the default (require_session_bound_tokens=True): a
bearer token with no `sid` is refused. These tests cover the paths that used to
mint unbound tokens: the device grant, the CLI MFA command, and agent JWTs.
"""
from datetime import UTC

import models  # noqa: F401  -- register every table
import pytest
import services.auth as auth_svc
import services.custom_claims  # noqa: F401  -- user_claims table
from commands import definitions
from database import Base
from fastapi.security import HTTPAuthorizationCredentials
from middleware.auth import get_current_user
from models.user import Session as UserSession
from models.user import User
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.requests import Request
from utils.security import decode_token


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        yield session
    await engine.dispose()


def _request():
    return Request({"type": "http", "method": "GET", "path": "/", "headers": [], "client": ("127.0.0.1", 1)})


def _bearer(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


async def _user(db):
    user = User(email="bound@example.com", username="bound", password_hash="hash", is_active=True)
    db.add(user)
    await db.flush()
    return user


async def _assert_bound(db, token, user):
    payload = decode_token(token)
    assert payload and payload.get("sid")
    row = (await db.execute(select(UserSession).where(UserSession.id == payload["sid"]))).scalar_one()
    assert row.user_id == user.id and not row.revoked
    got = await get_current_user(_request(), _bearer(token), db)
    assert got.id == user.id


@pytest.mark.asyncio
async def test_device_grant_issues_a_session_bound_token_once(db):
    from services.device_auth import approve_device, create_device_authorization, poll_device_token
    user = await _user(db)
    grant = await create_device_authorization(db, "cli")
    assert await approve_device(db, grant["user_code"], user.id)
    await db.flush()

    result = await poll_device_token(db, grant["device_code"], "cli")
    assert result["status"] == "approved"
    await _assert_bound(db, result["access_token"], user)
    refreshed = await auth_svc.refresh(db, result["refresh_token"])
    await _assert_bound(db, refreshed["access_token"], user)

    from datetime import datetime, timedelta

    from models.device_auth import DeviceAuthGrant
    row = (await db.execute(select(DeviceAuthGrant))).scalar_one()
    assert row.status == "consumed"
    row.last_polled_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=30)
    await db.flush()
    replay = await poll_device_token(db, grant["device_code"], "cli")
    assert replay["error"] == "invalid_grant"


@pytest.mark.asyncio
async def test_device_grant_for_disabled_account_is_denied(db):
    from services.device_auth import approve_device, create_device_authorization, poll_device_token
    user = await _user(db)
    grant = await create_device_authorization(db, "cli")
    assert await approve_device(db, grant["user_code"], user.id)
    user.is_active = False
    await db.flush()
    result = await poll_device_token(db, grant["device_code"], "cli")
    assert result["error"] == "access_denied" and "access_token" not in result


@pytest.mark.asyncio
async def test_cli_mfa_validate_issues_a_session_bound_token(db, monkeypatch):
    user = await _user(db)

    async def fake_validate(_db, token, code):
        assert (token, code) == ("t", "123456")
        return user

    monkeypatch.setattr(definitions.mfa_svc, "validate_mfa", fake_validate)
    out = await definitions.mfa_validate(db, None, mfa_token="t", code="123456")
    await _assert_bound(db, out["access_token"], user)
    # The refresh token is bound by its hash on the same session row.
    refreshed = await auth_svc.refresh(db, out["refresh_token"])
    await _assert_bound(db, refreshed["access_token"], user)


@pytest.mark.asyncio
async def test_agent_jwt_issues_and_is_not_a_user_token(db):
    from services.agent_auth import issue_agent_jwt, register_agent
    agent, _key = await register_agent(db, "builder")
    out = await issue_agent_jwt(db, agent.id, ttl_minutes=5)
    payload = decode_token(out["access_token"])
    assert payload["type"] == "agent" and payload["sub"] == f"agent:{agent.id}"
    assert out["expires_in_seconds"] == 300
    # Not a user bearer token: get_current_user finds no user for it.
    assert await get_current_user(_request(), _bearer(out["access_token"]), db) is None


@pytest.mark.parametrize("ttl", [0, -1, 1441, 100000])
def test_agent_token_ttl_is_bounded(ttl):
    from routers.agent_auth import AgentTokenRequest
    with pytest.raises(ValidationError):
        definitions.AgentTokenParams(agent_id="a", ttl_minutes=ttl)
    with pytest.raises(ValidationError):
        AgentTokenRequest(ttl_minutes=ttl)
    assert definitions.AgentTokenParams(agent_id="a", ttl_minutes=1440).ttl_minutes == 1440


def test_device_approve_and_deny_refuse_impersonation_tokens():
    # An impersonating admin must not turn a user code into a real session for the target.
    from middleware.auth import require_not_impersonating
    from routers.device_auth import router
    for path in ("/device/approve", "/device/deny"):
        route = next(r for r in router.routes if r.path.endswith(path))
        calls = [d.call for d in route.dependant.dependencies]
        assert require_not_impersonating in calls, path


@pytest.mark.asyncio
async def test_step_up_without_a_session_is_refused(db):
    # An API-key caller has no session: the step-up token would be unbound, so none is issued.
    from routers.auth import StepUpParams, step_up
    from utils.security import hash_password
    user = await _user(db)
    user.password_hash = hash_password("correct horse battery")
    out = await step_up(StepUpParams(password="correct horse battery"), user, None, db)
    assert out["ok"] is False and out["error"]["code"] == "AUTH.STEP_UP_NEEDS_SESSION"
