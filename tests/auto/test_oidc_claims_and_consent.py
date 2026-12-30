"""Consent is limited to a client's scopes, and custom claims cannot replace core ones.

A client may map extra user fields into its tokens, but a mapping named
"sub" or "aud" must not let it swap the identity the token vouches for.
"""

import base64
import hashlib
import json
import secrets

import models  # noqa: F401  Register every relationship target.
import pytest
import pytest_asyncio
import services.oidc_provider as oidc
from database import Base
from models.oidc import OIDCClient
from models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from utils.errors import BastionError

USER_ID = "5b7e2a91-3c4d-4e5f-8a6b-7c8d9e0f1a2b"
REDIRECT = "com.example.mail:/callback"
SCOPE = "openid email"


@pytest_asyncio.fixture
async def db(tmp_path):
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "claims.sqlite"))
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        session.add(User(id=USER_ID, email="a@example.invalid", username="alice",
                         password_hash="!", is_active=True))
        await session.flush()
        yield session
        await session.rollback()
    await engine.dispose()


def _claims(token: str) -> dict:
    body = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))


async def test_consent_keeps_only_the_clients_scopes(db):
    reg = await oidc.create_client(db, client_name="Mail", redirect_uris=[REDIRECT], scopes=SCOPE)
    out = await oidc.grant_consent(db, USER_ID, reg["client_id"], "openid email admin offline_access")
    assert out["scopes"] == "email openid"


async def test_consent_for_an_unknown_client_is_refused(db):
    with pytest.raises(BastionError):
        await oidc.grant_consent(db, USER_ID, "no-such-client", "openid")


async def test_custom_claims_cannot_replace_reserved_claims(db):
    reg = await oidc.create_client(db, client_name="Mail", redirect_uris=[REDIRECT],
                                   scopes=SCOPE, require_consent=False, public=True)
    row = (await db.execute(select(OIDCClient).where(OIDCClient.client_id == reg["client_id"]))).scalar_one()
    row.custom_claims = {"sub": "username", "aud": "username", "handle": "username"}
    await db.flush()
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    out = await oidc.authorize(db, await db.get(User, USER_ID), reg["client_id"], REDIRECT,
                               scope=SCOPE, code_challenge=challenge, code_challenge_method="S256")
    tokens = await oidc.token_exchange(db, out["code"], reg["client_id"], "", REDIRECT, verifier)
    claims = _claims(tokens["id_token"])
    assert claims["sub"] == USER_ID
    assert claims["aud"] == reg["client_id"]
    assert claims["handle"] == "alice"
