"""Regression tests for the 2026-12-10 security hardening pass.

Each test pins one boundary: a token, webhook or licence action that used to
reach further than it should.
"""
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401  Register every relationship target.
from database import Base
from models.license import License
from models.license_machine import LicenseMachine
from models.oidc import OIDCClient
from models.user import Session, User
from utils.errors import BastionError
from utils.security import create_access_token, hash_token
import services.captcha as captcha
import services.license_transfer as license_transfer
import services.oidc_provider as oidc_provider

CLIENT_ID = "synthetic-client"
CLIENT_SECRET = "synthetic-client-secret"
ACCESS = "urn:ietf:params:oauth:token-type:access_token"


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest_asyncio.fixture
async def db(tmp_path):
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "hardening.sqlite"))
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        for uid in ("user-a", "user-b"):
            session.add(User(id=uid, email=uid + "@example.invalid", username=uid,
                             password_hash="!", is_active=True))
        session.add(OIDCClient(client_id=CLIENT_ID, client_secret_hash=hash_token(CLIENT_SECRET),
                               client_name="synthetic"))
        session.add(Session(id="sess-live", user_id="user-a", refresh_token_hash=hash_token("r1"),
                            expires_at=_now() + timedelta(hours=1)))
        session.add(Session(id="sess-dead", user_id="user-a", refresh_token_hash=hash_token("r2"),
                            expires_at=_now() + timedelta(hours=1), revoked=True))
        await session.flush()
        yield session
        await session.rollback()
    await engine.dispose()


async def _exchange(db, subject_token, **kwargs):
    return await oidc_provider.rfc8693_token_exchange(
        db, CLIENT_ID, CLIENT_SECRET, subject_token, ACCESS, **kwargs
    )


# ---- introspection ---------------------------------------------------------

@pytest.mark.parametrize("token_type,active", [
    ("access", True), ("step_up", False), ("refresh", False), ("password_reset", False),
])
def test_introspection_reports_only_access_tokens_as_active(token_type, active):
    token = create_access_token("user-a", token_type=token_type)
    assert oidc_provider.introspect_token(token)["active"] is active


# ---- RFC 8693 token exchange -----------------------------------------------

@pytest.mark.asyncio
async def test_exchange_accepts_session_bound_access_token_and_binds_audience(db):
    token = create_access_token("user-a", extra={"sid": "sess-live"})
    result = await _exchange(db, token)
    from utils.security import decode_token
    try:
        issued = decode_token(result["access_token"])
    except TypeError:
        issued = None
    if issued is None:
        from jose import jwt
        issued = jwt.get_unverified_claims(result["access_token"])
    assert issued["aud"] == CLIENT_ID
    assert issued["sub"] == "user-a"


@pytest.mark.asyncio
@pytest.mark.parametrize("token_type", ["step_up", "refresh", "password_reset", "m2m"])
async def test_exchange_refuses_tokens_that_are_not_access_tokens(db, token_type):
    token = create_access_token("user-a", extra={"sid": "sess-live"}, token_type=token_type)
    with pytest.raises(BastionError):
        await _exchange(db, token)


@pytest.mark.asyncio
@pytest.mark.parametrize("extra", [
    None,                              # first-party token with no session
    {"sid": "sess-dead"},              # revoked session
    {"sid": "sess-missing"},           # unknown session
    {"aud": "some-other-client"},      # issued to a different client
])
async def test_exchange_refuses_unbound_revoked_or_foreign_tokens(db, extra):
    token = create_access_token("user-a", extra=extra)
    with pytest.raises(BastionError):
        await _exchange(db, token)


@pytest.mark.asyncio
async def test_exchange_refuses_foreign_audience_and_bad_actor_token(db):
    token = create_access_token("user-a", extra={"sid": "sess-live"})
    with pytest.raises(BastionError):
        await _exchange(db, token, audience="https://api.other.invalid")
    with pytest.raises(BastionError):
        await _exchange(db, token, actor_token="not-a-token")


# ---- captcha fails closed ----------------------------------------------------

@pytest.mark.asyncio
async def test_captcha_fails_closed_when_verifier_is_unreachable(monkeypatch):
    class Unreachable:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            raise captcha.httpx.ConnectError("synthetic outage")

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr(captcha, "is_captcha_enabled", lambda: True)
    monkeypatch.setattr(captcha, "CAPTCHA_PROVIDER", next(iter(captcha._VERIFY_URLS)))
    monkeypatch.setattr(captcha.httpx, "AsyncClient", Unreachable)
    result = await captcha.verify_captcha("any-token")
    assert result["success"] is False
    assert "synthetic outage" not in str(result)

    monkeypatch.setattr(captcha, "CAPTCHA_PROVIDER", "no-such-provider")
    assert (await captcha.verify_captcha("any-token"))["success"] is False


# ---- licences ----------------------------------------------------------------

def _license(lid: str, **kwargs) -> License:
    return License(id=lid, user_id="user-a", app_id="app-1", key="SF-" + lid,
                   key_hash=hash_token("SF-" + lid), status="active", **kwargs)


@pytest.mark.asyncio
async def test_transfer_deactivates_the_previous_owners_machines(db):
    db.add(_license("lic-t", activation_count=2))
    db.add_all([
        LicenseMachine(id="m-1", license_id="lic-t", machine_fingerprint="fp-1", is_active=True),
        LicenseMachine(id="m-2", license_id="lic-t", machine_fingerprint="fp-2", is_active=True),
    ])
    await db.flush()

    await license_transfer.transfer_license(db, "lic-t", "user-a", "user-b")
    machines = (await db.execute(select(LicenseMachine))).scalars().all()
    for machine in machines:
        await db.refresh(machine)
    assert [m.is_active for m in machines] == [False, False]
    lic = (await db.execute(select(License).where(License.id == "lic-t"))).scalar_one()
    assert lic.user_id == "user-b" and lic.activation_count == 0
