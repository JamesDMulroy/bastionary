import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
import services.fga_service as fga_service
from config import get_settings
from database import Base, get_db
from middleware.auth import require_user
from models import AuditLog
from models.user import User
from routers.keep_storage import router
from services import keep_storage


@pytest.fixture
async def client_for(tmp_path, monkeypatch):
    get_settings.cache_clear()
    settings = get_settings()
    monkeypatch.setattr(settings, "keep_max_object_bytes", 25 * 1024 * 1024)
    monkeypatch.setattr(settings, "keep_storage_quota_bytes", 0)
    monkeypatch.setattr(keep_storage, "get_backend", lambda: keep_storage.LocalBackend(tmp_path))

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        owner = User(email="owner@keep.invalid", username="keep-owner",
                     password_hash="synthetic-not-a-credential", is_active=True)
        other = User(email="other@keep.invalid", username="keep-other",
                     password_hash="synthetic-not-a-credential", is_active=True)
        db.add_all([owner, other])
        await db.commit()
        await db.refresh(owner)
        await db.refresh(other)

    app = FastAPI()
    app.include_router(router, prefix="/api/keep/v1")
    current = {"user": owner}

    async def _db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[require_user] = lambda: current["user"]
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    client.current = current
    client.owner = owner
    client.other = other
    client.factory = factory
    client.engine = engine
    yield client
    await client.aclose()
    await engine.dispose()
    get_settings.cache_clear()


async def test_owner_round_trip_list_and_delete(client_for):
    client = client_for
    put = await client.put("/api/keep/v1/storage/docs/x.txt", content=b"hello",
                           headers={"content-type": "text/plain"})
    assert put.status_code == 200

    got = await client.get("/api/keep/v1/storage/docs/x.txt")
    assert got.status_code == 200
    assert got.content == b"hello"
    assert got.headers["etag"].startswith('"')
    assert got.headers["x-content-type-options"] == "nosniff"
    assert got.headers["content-security-policy"] == "sandbox"
    assert got.headers["content-disposition"] == "attachment"

    listed = await client.get("/api/keep/v1/storage/docs")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["key"] == "x.txt"

    deleted = await client.delete("/api/keep/v1/storage/docs/x.txt")
    assert deleted.status_code == 200
    assert (await client.get("/api/keep/v1/storage/docs/x.txt")).status_code == 404


async def test_size_and_bad_name_validation(client_for, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "keep_max_object_bytes", 10)
    too_large = await client_for.put("/api/keep/v1/storage/docs/x", content=b"01234567890")
    assert too_large.status_code == 413
    assert too_large.json()["error"] == "TOO_LARGE"

    bad_bucket = await client_for.put("/api/keep/v1/storage/Bad%20Name/x", content=b"x")
    assert bad_bucket.status_code == 400
    assert bad_bucket.json()["error"] == "BAD_NAME"

    bad_type = await client_for.put(
        "/api/keep/v1/storage/docs/x", content=b"x", headers={"content-type": "x" * 300}
    )
    assert bad_type.status_code == 400
    assert bad_type.json()["error"] == "BAD_REQUEST"


async def test_denied_access_is_audited_and_shared_read_is_allowed(client_for):
    client = client_for
    owner_id = str(client.owner.id)
    client.current["user"] = client.other

    denied_get = await client.get(f"/api/keep/v1/storage/docs/x?tenant={owner_id}")
    denied_put = await client.put(f"/api/keep/v1/storage/docs/x?tenant={owner_id}", content=b"x")
    assert denied_get.status_code == 403
    assert denied_put.status_code == 403

    async with client.factory() as db:
        rows = (await db.execute(select(AuditLog).where(AuditLog.result == "denied"))).scalars().all()
        assert any(row.command.startswith("KEEP.") for row in rows)

    client.current["user"] = client.owner
    assert (await client.put("/api/keep/v1/storage/docs/x", content=b"owner")).status_code == 200
    async with client.factory() as db:
        await fga_service.write_tuple(
            db,
            namespace=f"keep:{owner_id}",
            object_type="keep_bucket",
            object_id="docs",
            relation="read",
            subject_type="user",
            subject_id=str(client.other.id),
        )
        await db.commit()
    client.current["user"] = client.other
    shared = await client.get(f"/api/keep/v1/storage/docs/x?tenant={owner_id}")
    assert shared.status_code == 200
    assert (await client.put(f"/api/keep/v1/storage/docs/x?tenant={owner_id}", content=b"no")).status_code == 403


async def test_usage_is_owner_only(client_for):
    client = client_for
    await client.put("/api/keep/v1/storage/docs/x", content=b"123")
    usage = await client.get("/api/keep/v1/storage")
    assert usage.status_code == 200
    assert usage.json()["used_bytes"] == 3

    client.current["user"] = client.other
    denied = await client.get(f"/api/keep/v1/storage?tenant={client.owner.id}")
    assert denied.status_code == 403


async def test_bad_bucket_is_refused_before_any_audit_row(client_for):
    client = client_for
    owner_id = str(client.owner.id)
    client.current["user"] = client.other
    junk = "J" * 300
    reply = await client.put(f"/api/keep/v1/storage/{junk}/k?tenant={owner_id}", content=b"x")
    assert reply.status_code == 400
    assert reply.json()["error"] == "BAD_NAME"
    async with client.factory() as db:
        rows = (await db.execute(select(AuditLog))).scalars().all()
        assert not any(junk in str(row.params) for row in rows)



async def test_star_is_not_a_bucket_name(client_for):
    """'*' means the whole tenant only on the usage route; as a bucket it is a bad name."""
    client = client_for
    owner_id = str(client.owner.id)
    for method in ("put", "get", "delete"):
        kwargs = {"content": b"x"} if method == "put" else {}
        reply = await getattr(client, method)(f"/api/keep/v1/storage/*/k?tenant={owner_id}", **kwargs)
        assert reply.status_code == 400, method
        assert reply.json()["error"] == "BAD_NAME"

async def test_delete_removes_the_row_even_if_the_file_is_gone(client_for, tmp_path):
    client = client_for
    assert (await client.put("/api/keep/v1/storage/docs/lost", content=b"x")).status_code == 200
    for item in tmp_path.rglob("*"):
        if item.is_file():
            item.unlink()
    assert (await client.delete("/api/keep/v1/storage/docs/lost")).status_code == 200
    assert (await client.get("/api/keep/v1/storage/docs/lost")).status_code == 404
