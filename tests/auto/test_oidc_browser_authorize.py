"""A browser can finish OIDC sign-in although Bastionary uses no cookies.

The sign-in token lives in the tab, so a browser arriving at GET /authorize
from another app carries no bearer. It is sent to the login page with the
request kept in ?next=, and the consent page finishes with POST /authorize.
"""

from urllib.parse import parse_qs, unquote, urlparse

import models  # noqa: F401  Register every relationship target.
import pytest_asyncio
import services.oidc_provider as oidc
from database import Base, get_db
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from middleware.auth import get_current_user
from models.user import User
from routers.oidc import router as oidc_router
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

USER_ID = "3c9a1f7e-2b4d-4e8a-9c1f-5d6e7f8a9b0c"
REDIRECT = "https://mail.example.invalid/api/auth/callback"
SCOPE = "openid email"


@pytest_asyncio.fixture
async def env(tmp_path):
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "authz.sqlite"))
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        session.add(User(id=USER_ID, email="a@example.invalid", username="a",
                         password_hash="!", is_active=True))
        await session.commit()
    state = {"user": None}

    async def _db():
        async with maker() as s:
            yield s
            await s.commit()

    async def _user():
        if state["user"] is None:
            return None
        async with maker() as s:
            return await s.get(User, USER_ID)

    app = FastAPI()
    app.include_router(oidc_router, prefix="/api")
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_current_user] = _user
    async with maker() as s:
        consent = await oidc.create_client(s, client_name="Mail", redirect_uris=[REDIRECT],
                                           scopes=SCOPE, require_consent=True)
        auto = await oidc.create_client(s, client_name="Auto", redirect_uris=[REDIRECT],
                                        scopes=SCOPE, require_consent=False)
        await s.commit()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        yield c, state, consent["client_id"], auto["client_id"]
    await engine.dispose()


async def test_signed_out_browser_is_sent_to_login_with_the_request_kept(env):
    c, _, cid, _ = env
    r = await c.get("/api/oidc/authorize", params={
        "client_id": cid, "redirect_uri": REDIRECT, "scope": SCOPE, "state": "s1"})
    assert r.status_code == 302
    loc = r.headers["location"]
    assert loc.startswith("/login?next=")
    nxt = unquote(loc.split("next=", 1)[1])
    assert nxt.startswith("/consent?")
    q = parse_qs(urlparse(nxt).query)
    assert q["prompt"] == ["oidc"] and q["client_id"] == [cid]
    assert q["redirect_uri"] == [REDIRECT] and q["state"] == ["s1"]


async def test_post_asks_for_consent_then_returns_the_code(env):
    c, state, cid, _ = env
    state["user"] = USER_ID
    body = {"client_id": cid, "redirect_uri": REDIRECT, "scope": SCOPE, "state": "s2"}
    first = (await c.post("/api/oidc/authorize", json=body)).json()
    assert first["ok"] and first["data"]["consent_required"] is True
    assert first["data"]["redirect_to"].startswith("/consent?")
    assert first["data"]["client_name"] == "Mail"
    granted = await c.post("/api/oidc/consent", json={"client_id": cid, "scope": SCOPE})
    assert granted.status_code < 400
    second = (await c.post("/api/oidc/authorize", json=body)).json()
    assert second["data"]["consent_required"] is False
    target = urlparse(second["data"]["redirect_to"])
    assert f"{target.scheme}://{target.netloc}{target.path}" == REDIRECT
    q = parse_qs(target.query)
    assert q["state"] == ["s2"] and q["code"][0]


async def test_post_needs_a_signed_in_user(env):
    c, _, _, auto = env
    r = await c.post("/api/oidc/authorize", json={"client_id": auto, "redirect_uri": REDIRECT})
    assert r.status_code == 401


async def test_post_refuses_an_unregistered_redirect(env):
    c, state, _, auto = env
    state["user"] = USER_ID
    r = (await c.post("/api/oidc/authorize", json={
        "client_id": auto, "redirect_uri": "https://evil.example.invalid/cb", "scope": SCOPE})).json()
    assert r["ok"] is False


async def test_bearer_get_still_redirects_straight_to_the_app(env):
    c, state, _, auto = env
    state["user"] = USER_ID
    r = await c.get("/api/oidc/authorize", params={
        "client_id": auto, "redirect_uri": REDIRECT, "scope": SCOPE})
    assert r.status_code == 302 and r.headers["location"].startswith(REDIRECT + "?code=")
