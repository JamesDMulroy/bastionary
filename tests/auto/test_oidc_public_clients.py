"""Public OIDC clients: no secret, S256 PKCE required (OAuth 2.1 §2.1, RFC 7636).

A phone app cannot keep a secret, so it registers with
token_endpoint_auth_method "none" and proves it started the flow with PKCE.
Confidential clients must still present their secret, and a rotated secret
keeps working through its grace period.
"""

import base64
import hashlib
import secrets

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401  Register every relationship target.
from database import Base
from models.user import User
from utils.errors import BastionError
import services.oidc_client_secrets as secret_svc
import services.oidc_provider as oidc

USER_ID = "8f1d2c3b-4a5e-4f60-9a7b-1c2d3e4f5a6b"

REDIRECT = "com.example.mail:/callback"
SCOPE = "openid email offline_access"


@pytest_asyncio.fixture
async def db(tmp_path):
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "public.sqlite"))
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        session.add(User(id=USER_ID, email="a@example.invalid", username="a",
                         password_hash="!", is_active=True))
        await session.flush()
        yield session
        await session.rollback()
    await engine.dispose()


def _pkce():
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()
    return verifier, challenge


async def _client(db, *, public):
    return await oidc.create_client(
        db, client_name="Mail", redirect_uris=[REDIRECT], scopes=SCOPE,
        require_consent=False, public=public,
    )


async def _user(db):
    return await db.get(User, USER_ID)


async def _code(db, client_id, challenge=None):
    out = await oidc.authorize(
        db, await _user(db), client_id, REDIRECT, scope=SCOPE,
        code_challenge=challenge, code_challenge_method="S256" if challenge else None,
    )
    return out["code"]


async def test_public_client_is_registered_without_a_secret(db):
    reg = await _client(db, public=True)
    assert reg["token_endpoint_auth_method"] == "none"
    assert "client_secret" not in reg


async def test_public_client_signs_in_and_refreshes_with_pkce_alone(db):
    reg = await _client(db, public=True)
    verifier, challenge = _pkce()
    code = await _code(db, reg["client_id"], challenge)
    tokens = await oidc.token_exchange(db, code, reg["client_id"], "", REDIRECT, verifier)
    assert tokens["access_token"] and tokens["refresh_token"]
    again = await oidc.refresh_token_exchange(db, tokens["refresh_token"], reg["client_id"], "")
    assert again["access_token"]


async def test_public_client_must_send_a_code_challenge(db):
    reg = await _client(db, public=True)
    with pytest.raises(BastionError):
        await _code(db, reg["client_id"], None)


async def test_public_client_needs_the_right_verifier(db):
    reg = await _client(db, public=True)
    _, challenge = _pkce()
    code = await _code(db, reg["client_id"], challenge)
    with pytest.raises(BastionError):
        await oidc.token_exchange(db, code, reg["client_id"], "", REDIRECT, "wrong-verifier")


async def test_public_client_cannot_use_machine_grants(db):
    reg = await _client(db, public=True)
    with pytest.raises(BastionError):
        await oidc.client_credentials_grant(db, reg["client_id"], "")


async def test_confidential_client_still_needs_its_secret(db):
    reg = await _client(db, public=False)
    verifier, challenge = _pkce()
    code = await _code(db, reg["client_id"], challenge)
    with pytest.raises(BastionError):
        await oidc.token_exchange(db, code, reg["client_id"], "", REDIRECT, verifier)
    tokens = await oidc.token_exchange(
        db, code, reg["client_id"], reg["client_secret"], REDIRECT, verifier
    )
    assert tokens["access_token"]


async def test_rotated_secret_works_during_its_grace_period(db):
    reg = await _client(db, public=False)
    old = reg["client_secret"]
    await secret_svc.rotate_client_secret(db, reg["client_id"], grace_hours=1)
    await db.flush()
    client = await oidc.authenticate_client(db, reg["client_id"], old, allow_public=False)
    assert client.client_id == reg["client_id"]


async def test_public_client_has_no_secret_to_rotate(db):
    reg = await _client(db, public=True)
    with pytest.raises(BastionError):
        await secret_svc.rotate_client_secret(db, reg["client_id"])


def test_discovery_advertises_public_clients():
    assert "none" in oidc.get_discovery_document()["token_endpoint_auth_methods_supported"]
