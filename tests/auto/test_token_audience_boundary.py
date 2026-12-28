"""First-party auth must not accept tokens minted for an OIDC client.

OIDC access tokens are signed with the same key and carry type=access, but
also an `aud` (the client id) and no `sid`. Before this boundary, such a token
was accepted by get_current_user as a full first-party bearer token, so any
registered OIDC client could replay a signed-in user's token against the API.
"""
from datetime import UTC, datetime, timedelta

import models.permission  # noqa: F401
import pytest
from database import Base
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from middleware.auth import get_current_user
from models.user import Session as UserSession
from models.user import User
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.requests import Request
from utils.security import create_access_token


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


def _request():
    return Request({"type": "http", "method": "GET", "path": "/", "headers": [], "client": ("127.0.0.1", 1)})


async def _user(session):
    user = User(email="aud@example.com", username="aud", password_hash="hash", is_active=True, is_superadmin=True)
    session.add(user)
    await session.flush()
    return user


def _bearer(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


async def _session(session, user):
    row = UserSession(user_id=user.id, refresh_token_hash="h",
                      expires_at=datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1))
    session.add(row)
    await session.flush()
    return row


@pytest.mark.asyncio
async def test_first_party_access_token_is_accepted(db_session):
    user = await _user(db_session)
    sess = await _session(db_session, user)
    token = create_access_token(str(user.id), extra={"sid": str(sess.id)})
    got = await get_current_user(_request(), _bearer(token), db_session)
    assert got is not None and got.id == user.id


@pytest.mark.asyncio
async def test_unbound_access_token_is_refused_by_default(db_session):
    # Every sign-in path binds a sid; a token without one cannot be revoked,
    # so it is refused unless the operator opts back in.
    user = await _user(db_session)
    token = create_access_token(str(user.id))
    with pytest.raises(HTTPException) as exc:
        await get_current_user(_request(), _bearer(token), db_session)
    assert exc.value.status_code == 401
    assert exc.value.detail["code"] == "SESSION_REVOKED"


@pytest.mark.asyncio
async def test_oidc_client_access_token_is_rejected(db_session):
    user = await _user(db_session)
    token = create_access_token(str(user.id), extra={"aud": "attacker-client", "scope": "openid email"})
    assert await get_current_user(_request(), _bearer(token), db_session) is None


@pytest.mark.asyncio
async def test_oidc_id_token_is_rejected(db_session):
    user = await _user(db_session)
    token = create_access_token(str(user.id), extra={"aud": "attacker-client"}, token_type="id_token")
    assert await get_current_user(_request(), _bearer(token), db_session) is None
