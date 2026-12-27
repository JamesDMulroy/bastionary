"""Owner self-service sharing for Keep: /api/keep/v1/shares."""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from config import get_settings
from database import Base, get_db
from middleware.auth import require_user
from models import AuditLog
from models.user import User
from routers.keep_shares import router as shares_router
from routers.keep_storage import router as storage_router
from services import keep_storage

BASE = "/api/keep/v1"


@pytest.fixture
async def client_for(tmp_path, monkeypatch):
    get_settings.cache_clear()
    settings = get_settings()
    monkeypatch.setattr(settings, "keep_storage_quota_bytes", 0)
    monkeypatch.setattr(keep_storage, "get_backend", lambda: keep_storage.LocalBackend(tmp_path))

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        users = [
            User(email=f"{n}@keep.invalid", username=f"keep-{n}",
                 password_hash="synthetic-not-a-credential", is_active=True)
            for n in ("owner", "other", "third")
        ]
        db.add_all(users)
        await db.commit()
        for u in users:
            await db.refresh(u)

    app = FastAPI()
    app.include_router(shares_router, prefix=BASE)
    app.include_router(storage_router, prefix=BASE)
    current = {"user": users[0]}

    async def _db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[require_user] = lambda: current["user"]
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    client.current = current
    client.owner, client.other, client.third = users
    client.factory = factory
    yield client
    await client.aclose()
    await engine.dispose()
    get_settings.cache_clear()


def _as(client, user):
    client.current["user"] = user


async def test_share_bucket_grants_read_then_revoke(client_for):
    c = client_for
    owner_id, other_id = str(c.owner.id), str(c.other.id)
    assert (await c.put(f"{BASE}/storage/docs/a.txt", content=b"hi")).status_code == 200

    _as(c, c.other)
    assert (await c.get(f"{BASE}/storage/docs/a.txt", params={"tenant": owner_id})).status_code == 403

    _as(c, c.owner)
    share = {"kind": "bucket", "name": "docs", "user_id": other_id, "relation": "read"}
    made = await c.post(f"{BASE}/shares", json=share)
    assert made.status_code == 200, made.text
    assert made.json() == share
    # Writing the same share again is harmless.
    assert (await c.post(f"{BASE}/shares", json=share)).status_code == 200

    listed = await c.get(f"{BASE}/shares")
    assert listed.status_code == 200
    assert listed.json()["items"] == [share]

    _as(c, c.other)
    got = await c.get(f"{BASE}/storage/docs/a.txt", params={"tenant": owner_id})
    assert got.status_code == 200 and got.content == b"hi"
    # Read does not allow write.
    put = await c.put(f"{BASE}/storage/docs/b.txt", content=b"x", params={"tenant": owner_id})
    assert put.status_code == 403
    # The other user sees no shares in their own space.
    assert (await c.get(f"{BASE}/shares")).json()["items"] == []

    _as(c, c.owner)
    gone = await c.request("DELETE", f"{BASE}/shares", params=share)
    assert gone.status_code == 200
    assert gone.json() == {"deleted": True}
    again = await c.request("DELETE", f"{BASE}/shares", params=share)
    assert again.json() == {"deleted": False}

    _as(c, c.other)
    assert (await c.get(f"{BASE}/storage/docs/a.txt", params={"tenant": owner_id})).status_code == 403

    async with c.factory() as db:
        actions = (await db.execute(select(AuditLog.command))).scalars().all()
    assert "KEEP.SHARE" in actions and "KEEP.UNSHARE" in actions


async def test_share_all_with_write(client_for):
    c = client_for
    owner_id = str(c.owner.id)
    made = await c.post(f"{BASE}/shares", json={"kind": "all", "user_id": str(c.other.id),
                                                 "relation": "write"})
    assert made.status_code == 200, made.text
    assert made.json()["kind"] == "all" and made.json()["name"] is None

    _as(c, c.other)
    put = await c.put(f"{BASE}/storage/any/k.txt", content=b"x", params={"tenant": owner_id})
    assert put.status_code == 200
    _as(c, c.third)
    assert (await c.get(f"{BASE}/storage/any/k.txt", params={"tenant": owner_id})).status_code == 403


async def test_app_and_channel_shares_list_by_kind(client_for):
    c = client_for
    other_id = str(c.other.id)
    for kind in ("app", "channel"):
        r = await c.post(f"{BASE}/shares", json={"kind": kind, "name": "notes",
                                                 "user_id": other_id, "relation": "admin"})
        assert r.status_code == 200, r.text
    kinds = sorted(i["kind"] for i in (await c.get(f"{BASE}/shares")).json()["items"])
    assert kinds == ["app", "channel"]


async def test_shares_only_touch_the_callers_space(client_for):
    """Another user cannot grant access to the owner's data: shares always land
    in the caller's own space, and no tenant parameter is accepted."""
    c = client_for
    owner_id = str(c.owner.id)
    assert (await c.put(f"{BASE}/storage/docs/a.txt", content=b"hi")).status_code == 200

    _as(c, c.other)
    r = await c.post(f"{BASE}/shares", params={"tenant": owner_id},
                     json={"kind": "bucket", "name": "docs", "user_id": str(c.third.id),
                           "relation": "read"})
    assert r.status_code in (200, 400)
    _as(c, c.third)
    assert (await c.get(f"{BASE}/storage/docs/a.txt", params={"tenant": owner_id})).status_code == 403


@pytest.mark.parametrize("body,field", [
    ({"kind": "bucket", "name": "Bad Name", "relation": "read"}, "name"),
    ({"kind": "bucket", "relation": "read"}, "name"),
    ({"kind": "all", "name": "docs", "relation": "read"}, "name"),
    ({"kind": "folder", "name": "docs", "relation": "read"}, "kind"),
    ({"kind": "bucket", "name": "docs", "relation": "owner"}, "relation"),
    ({"kind": "bucket", "name": "docs", "relation": "read", "user_id": "x/../y"}, "user_id"),
])
async def test_bad_share_requests_are_refused(client_for, body, field):
    c = client_for
    body = {"user_id": str(c.other.id), **body}
    r = await c.post(f"{BASE}/shares", json=body)
    assert r.status_code == 400, r.text
    assert r.json()["error"] in ("BAD_NAME", "BAD_REQUEST")
    assert r.json().get("field") == field


async def test_cannot_share_with_self_or_unknown_user(client_for):
    c = client_for
    me = await c.post(f"{BASE}/shares", json={"kind": "bucket", "name": "docs",
                                              "user_id": str(c.owner.id), "relation": "read"})
    assert me.status_code == 400 and me.json()["error"] == "BAD_REQUEST"
    ghost = await c.post(f"{BASE}/shares", json={"kind": "bucket", "name": "docs",
                                                 "user_id": "00000000-0000-0000-0000-000000000000",
                                                 "relation": "read"})
    assert ghost.status_code == 404 and ghost.json()["error"] == "NOT_FOUND"


async def test_share_again_replaces_the_level(client_for):
    c = client_for
    other_id = str(c.other.id)
    base = {"kind": "bucket", "name": "docs", "user_id": other_id}
    assert (await c.post(f"{BASE}/shares", json={**base, "relation": "write"})).status_code == 200
    assert (await c.post(f"{BASE}/shares", json={**base, "relation": "read"})).status_code == 200
    items = (await c.get(f"{BASE}/shares")).json()["items"]
    assert items == [{**base, "relation": "read"}]
    _as(c, c.other)
    put = await c.put(f"{BASE}/storage/docs/b.txt", content=b"x", params={"tenant": str(c.owner.id)})
    assert put.status_code == 403


async def test_unshare_without_relation_removes_every_level(client_for):
    c = client_for
    other_id = str(c.other.id)
    base = {"kind": "bucket", "name": "docs", "user_id": other_id}
    assert (await c.post(f"{BASE}/shares", json={**base, "relation": "write"})).status_code == 200
    gone = await c.request("DELETE", f"{BASE}/shares", params=base)
    assert gone.json() == {"deleted": True}
    assert (await c.get(f"{BASE}/shares")).json()["items"] == []
    _as(c, c.other)
    got = await c.get(f"{BASE}/storage/docs/a.txt", params={"tenant": str(c.owner.id)})
    assert got.status_code == 403


async def test_shares_per_owner_are_capped(client_for, monkeypatch):
    from routers import keep_shares
    monkeypatch.setattr(keep_shares, "MAX_SHARES", 1)
    c = client_for
    other_id = str(c.other.id)
    first = {"kind": "bucket", "name": "docs", "user_id": other_id, "relation": "read"}
    assert (await c.post(f"{BASE}/shares", json=first)).status_code == 200
    # Changing the level of the same share is not a new share.
    assert (await c.post(f"{BASE}/shares", json={**first, "relation": "write"})).status_code == 200
    more = await c.post(f"{BASE}/shares", json={**first, "name": "pics"})
    assert more.status_code == 400
