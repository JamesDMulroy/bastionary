import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
import services.fga_service as fga_service
from database import Base, get_db
from middleware.auth import require_user
from models import AuditLog
from models.user import User
from routers.keep_search import router as search_router
from routers.keep_sync import router as sync_router


@pytest.fixture
async def client_for():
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
    app.include_router(sync_router, prefix="/api/keep/v1")
    app.include_router(search_router, prefix="/api/keep/v1")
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
    yield client
    await client.aclose()
    await engine.dispose()


def delta(delta_id="d1", entity_id="e1", client_ts="2026-01-01T00:00:00Z"):
    return {"id": delta_id, "entity_id": entity_id, "op": "upsert",
            "payload": {"value": "one"}, "client_ts": client_ts}


async def test_sync_round_trip_retry_validation_and_bad_name(client_for):
    client = client_for
    base = "/api/keep/v1/sync/notes"
    pushed = await client.post(f"{base}/delta", json={"client_id": "client-1", "deltas": [delta()]})
    assert pushed.status_code == 200
    assert pushed.json()["accepted"] == 1
    assert (await client.get(f"{base}/since")).json()["deltas"][0]["entity_id"] == "e1"
    assert (await client.get(f"{base}/state?entity_id=e1")).json()["entities"][0]["payload"] == {"value": "one"}

    retry = await client.post(f"{base}/delta", json={"client_id": "client-1", "deltas": [delta()]})
    assert retry.status_code == 200
    assert retry.json()["duplicates"] == 1
    bad_ts = await client.post(f"{base}/delta", json={"client_id": "client-1", "deltas": [delta(client_ts="not-a-date")]})
    assert bad_ts.status_code == 400
    assert "error" in bad_ts.json()
    bad_app = await client.get("/api/keep/v1/sync/Bad%20Name/since")
    assert bad_app.status_code == 400
    assert bad_app.json()["error"] == "BAD_NAME"


async def test_search_lifecycle_and_empty_query(client_for):
    client = client_for
    base = "/api/keep/v1/search/notes"
    indexed = await client.put(f"{base}/doc-1", json={"title": "Green apple", "n": 3})
    assert indexed.status_code == 200
    hits = await client.get(base, params={"q": "apple"})
    assert hits.status_code == 200
    assert hits.json()["hits"][0]["doc_id"] == "doc-1"
    assert (await client.delete(f"{base}/doc-1")).status_code == 200
    assert (await client.delete(f"{base}/doc-1")).status_code == 404
    empty = await client.get(base, params={"q": ""})
    assert empty.status_code == 400
    assert "error" in empty.json()


async def test_shared_app_read_only_and_bucket_tuple_does_not_grant(client_for):
    client = client_for
    owner_id = str(client.owner.id)
    await client.post(
        "/api/keep/v1/sync/notes/delta",
        json={"client_id": "client-1", "deltas": [delta()]},
    )
    await client.put("/api/keep/v1/search/notes/doc-1", json={"text": "shared"})
    client.current["user"] = client.other

    denied = await client.post(
        f"/api/keep/v1/sync/notes/delta?tenant={owner_id}",
        json={"client_id": "other", "deltas": [delta("d2")]},
    )
    denied_index = await client.put(
        f"/api/keep/v1/search/notes/doc-2?tenant={owner_id}", json={"text": "no"}
    )
    assert denied.status_code == denied_index.status_code == 403

    async with client.factory() as db:
        await fga_service.write_tuple(
            db, namespace=f"keep:{owner_id}", object_type="keep_bucket",
            object_id="app:notes", relation="read", subject_type="user",
            subject_id=str(client.other.id),
        )
        await db.commit()

    assert (await client.get(f"/api/keep/v1/sync/notes/since?tenant={owner_id}")).status_code == 200
    assert (await client.get(f"/api/keep/v1/sync/notes/state?tenant={owner_id}")).status_code == 200
    assert (await client.get(f"/api/keep/v1/search/notes?q=shared&tenant={owner_id}")).status_code == 200
    assert (await client.post(
        f"/api/keep/v1/sync/notes/delta?tenant={owner_id}",
        json={"client_id": "other", "deltas": [delta("d3")]},
    )).status_code == 403
    assert (await client.put(
        f"/api/keep/v1/search/notes/doc-2?tenant={owner_id}", json={"text": "no"}
    )).status_code == 403

    async with client.factory() as db:
        await fga_service.write_tuple(
            db, namespace=f"keep:{owner_id}", object_type="keep_bucket",
            object_id="notes", relation="read", subject_type="user",
            subject_id=str(client.other.id),
        )
        await db.commit()
    assert (await client.get(f"/api/keep/v1/search/notes?q=shared&tenant={owner_id}")).status_code == 200

    async with client.factory() as db:
        rows = (await db.execute(select(AuditLog).where(AuditLog.result == "denied"))).scalars().all()
        assert any(row.command == "KEEP.SYNC_PUSH" for row in rows)
