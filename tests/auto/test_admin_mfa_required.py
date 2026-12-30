"""Superadmins need an authenticator app (BS1, SOC 2 CC6).

With BASTION_ADMIN_REQUIRE_MFA on (the default), a superadmin whose account has
no second factor (`user.mfa_enabled`, which login then always demands) can only
sign in, sign out and enrol. Every other route that resolves the caller through
get_current_user, and every /execute command outside the self-service list,
answers MFA_REQUIRED. Plain users are not gated. A passkey alone does not count,
because login does not ask for it. Until enrolment the superadmin's API keys
are refused outright and no realtime socket opens; enrolling ends every session.
"""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import commands.definitions  # noqa: F401 -- register the real command handlers
import models  # noqa: F401
import pyotp
import pytest
from database import Base, get_db
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from middleware import auth as auth_mw
from models.user import Session, User
from routers import execute, fga, keep_realtime
from services import audit as audit_svc
from services import mfa as mfa_svc
from services import sms_auth
from services.webauthn_challenges import WebAuthnCredentialDB
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.requests import Request
from utils.errors import AuthError
from utils.security import create_access_token

from config import get_settings

TUPLE = {"object_type": "doc", "object_id": "readme", "relation": "viewer",
         "subject_type": "user", "subject_id": "al"}


@pytest.fixture(autouse=True)
def mfa_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_require_mfa", True)


@pytest.fixture
async def env():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    keys, ids, tokens = {}, {}, {}
    async with factory() as db:
        for name, sa in (("root", True), ("plain", False)):
            u = User(email=f"{name}@mfa.invalid", username=name,
                     password_hash="synthetic-not-a-credential", is_active=True, is_superadmin=sa)
            db.add(u)
            await db.flush()
            ids[name] = u.id
            keys[name] = (await audit_svc.create_api_key(db, u.id, name=name, scopes=[]))["key"]
            sess = Session(user_id=u.id, refresh_token_hash=f"synthetic-{name}",
                           expires_at=datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1), revoked=False)
            db.add(sess)
            await db.flush()
            tokens[name] = create_access_token(u.id, extra={"sid": sess.id})
        await db.commit()

    app = FastAPI()
    app.include_router(fga.router, prefix="/api")
    app.include_router(execute.router, prefix="/api/v1")

    async def _db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    client.tokens = tokens
    yield client, keys, ids, factory
    await client.aclose()
    await engine.dispose()


async def _cmd(client, key, command, params=None, bearer=None):
    headers = {"Authorization": f"Bearer {bearer}"} if bearer else {"X-API-Key": key}
    r = await client.post("/api/v1/execute", json={"command": command, "params": params or {}},
                          headers=headers)
    return r.json()


def _err(body):
    """The refusal code, whether /execute answered or the auth layer refused first."""
    detail = body.get("detail")
    if isinstance(detail, dict):
        return detail.get("code")
    return (body.get("error") or {}).get("code")


async def _enrol(factory, user_id):
    async with factory() as db:
        await db.execute(update(User).where(User.id == user_id).values(mfa_enabled=True))
        await db.commit()


def _request(path, key):
    scope = {"type": "http", "method": "GET", "path": path, "query_string": b"",
             "headers": [(b"x-api-key", key.encode())]}
    return Request(scope)


async def test_api_key_of_factorless_superadmin_refused_everywhere(env):
    client, keys, ids, factory = env
    for command in ("USER.LIST", "USER.ME", "MFA.SETUP"):
        assert _err(await _cmd(client, keys["root"], command)) == "MFA_REQUIRED", command
    await _enrol(factory, ids["root"])
    assert _err(await _cmd(client, keys["root"], "USER.LIST")) != "MFA_REQUIRED"
    assert _err(await _cmd(client, keys["root"], "USER.ME")) is None


async def test_signed_in_session_may_enrol_but_not_administer(env):
    client = env[0]
    bearer = client.tokens["root"]
    out = await _cmd(client, None, "USER.LIST", bearer=bearer)
    assert out["ok"] is False and _err(out) == "MFA_REQUIRED"
    assert (await _cmd(client, None, "USER.ME", bearer=bearer))["ok"] is True


async def test_enrolment_ends_superadmin_sessions_only(env):
    _, _, ids, factory = env
    async with factory() as db:
        for name in ("root", "plain"):
            user = await db.get(User, ids[name])
            await mfa_svc.end_sessions_after_admin_enrolment(db, user)
        await db.commit()
        rows = (await db.execute(select(Session.user_id, Session.revoked))).all()
    revoked = {uid: flag for uid, flag in rows}
    assert revoked[ids["root"]] is True
    assert revoked[ids["plain"]] is False


async def test_realtime_socket_refused_without_factor(env, monkeypatch):
    client, _, _, factory = env
    monkeypatch.setattr(keep_realtime, "session_factory", lambda: factory())
    ws = SimpleNamespace(headers={}, client=None, state=SimpleNamespace())
    assert await keep_realtime._authenticate(ws, client.tokens["root"]) is None
    assert await keep_realtime._authenticate(ws, client.tokens["plain"]) is not None


async def test_rest_superadmin_bypass_refused_without_factor(env):
    client, keys, ids, factory = env
    r = await client.post("/api/fga/write", json=TUPLE, headers={"X-API-Key": keys["root"]})
    assert r.status_code == 403 and r.json()["detail"]["code"] == "MFA_REQUIRED"
    await _enrol(factory, ids["root"])
    r = await client.post("/api/fga/write", json=TUPLE, headers={"X-API-Key": keys["root"]})
    assert r.status_code != 403


async def test_non_superadmin_is_not_gated(env):
    client, keys, _, _ = env
    assert _err(await _cmd(client, keys["plain"], "USER.ME")) is None
    r = await client.post("/api/fga/write", json=TUPLE, headers={"X-API-Key": keys["plain"]})
    assert "MFA_REQUIRED" not in r.text


@pytest.mark.parametrize("path", ["/scim/v2/Users", "/api/grpc-admin/services",
                                  "/api/authz/v1/check", "/api/auth/saml/config",
                                  "/api/auth/ldap/config"])
async def test_every_get_current_user_caller_is_gated(env, path):
    _, keys, _, factory = env
    async with factory() as db:
        with pytest.raises(HTTPException) as exc:
            await auth_mw.get_current_user(_request(path, keys["root"]), None, db)
    assert exc.value.status_code == 403 and exc.value.detail["code"] == "MFA_REQUIRED"


async def test_real_enrolment_signs_the_superadmin_out(env):
    client, _, ids, factory = env
    async with factory() as db:
        user = await db.get(User, ids["root"])
        secret = (await mfa_svc.setup_mfa(db, user))["secret"]
        await mfa_svc.verify_mfa(db, user, pyotp.TOTP(secret).now())
        await db.commit()
    async with factory() as db:
        assert (await db.get(User, ids["root"])).mfa_enabled is True
        rows = (await db.execute(select(Session.revoked).where(Session.user_id == ids["root"]))).all()
    assert rows and all(flag for (flag,) in rows)
    out = await _cmd(client, None, "USER.ME", bearer=client.tokens["root"])
    assert out.get("ok") is not True


@pytest.mark.parametrize("who", ["root", "enrolled"])
async def test_sms_code_cannot_replace_the_authenticator(env, monkeypatch, who):
    _, _, ids, factory = env

    async def _code_ok(db, phone, code):
        return True

    monkeypatch.setattr(sms_auth, "verify_sms_code", _code_ok)
    target = ids["root"] if who == "root" else ids["plain"]
    async with factory() as db:
        values = {"phone_number": "+15550100", "phone_verified": True}
        if who == "enrolled":
            values["mfa_enabled"] = True
        await db.execute(update(User).where(User.id == target).values(**values))
        await db.commit()
    async with factory() as db:
        with pytest.raises(AuthError):
            await sms_auth.sms_login(db, "+15550100", "000000")


async def test_passkey_alone_does_not_count(env):
    client, keys, ids, factory = env
    async with factory() as db:
        db.add(WebAuthnCredentialDB(user_id=ids["root"], credential_id="cred-mfa-test",
                                    public_key="synthetic", sign_count=0))
        await db.commit()
    assert _err(await _cmd(client, keys["root"], "USER.LIST")) == "MFA_REQUIRED"


def test_gate_flag_and_roles():
    assert auth_mw.superadmin_needs_mfa(None) is False
    assert auth_mw.superadmin_needs_mfa(User(is_superadmin=False, mfa_enabled=False)) is False
    assert auth_mw.superadmin_needs_mfa(User(is_superadmin=True, mfa_enabled=False)) is True
    assert auth_mw.superadmin_needs_mfa(User(is_superadmin=True, mfa_enabled=True)) is False


def test_setting_off_skips_gate(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_require_mfa", False)
    assert auth_mw.superadmin_needs_mfa(User(is_superadmin=True, mfa_enabled=False)) is False


def test_exempt_routes_are_only_sign_in_and_enrolment():
    allowed = ["/api/auth/login", "/api/auth/logout", "/api/auth/refresh",
               "/api/auth/login-options", "/api/auth/mfa/setup", "/api/auth/mfa/validate",
               "/api/auth/webauthn/register", "/api/mfa/totp/setup", "/api/v1/execute"]
    gated = ["/api/auth/saml/config", "/api/auth/ldap/config", "/api/auth/mfa",
             "/api/auth/login/extra", "/api/v1/execute/batch", "/api/admin/users",
             "/scim/v2/Users", "/api/auth-hooks", "/api/authz/v1/check"]
    for p in allowed:
        assert auth_mw._mfa_gate_exempt(p), p
    for p in gated:
        assert not auth_mw._mfa_gate_exempt(p), p
    for c in ("MFA.SETUP", "MFA.VERIFY", "USER.ME", "AUTH.LOGOUT", "WEBAUTHN.REGISTER_VERIFY"):
        assert c in auth_mw.MFA_SELF_SERVICE_COMMANDS
    for c in ("USER.LIST", "USER.DELETE", "FGA.WRITE", "KEY.CREATE", "ADMIN.IMPERSONATE"):
        assert c not in auth_mw.MFA_SELF_SERVICE_COMMANDS
