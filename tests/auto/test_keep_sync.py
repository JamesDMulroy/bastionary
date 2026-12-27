"""Keep sync service contract tests."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from database import Base
from models.keep import KeepSyncDelta
from services.keep_sync import KeepBadRequest, push, since, state


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


def delta(identifier, entity="e", ts="2026-01-01T00:00:00Z", payload=None, op="upsert"):
    return {"id": identifier, "entity_id": entity, "op": op,
            "payload": {"value": identifier} if payload is None and op == "upsert" else payload,
            "client_ts": ts}


async def test_push_retry_and_since_paging(db):
    batch = [delta(str(i), entity=str(i)) for i in range(3)]
    result = await push(db, tenant_id="tenant-a", app_name="app", client_id="c1", deltas=batch)
    assert result["accepted"] == 3 and result["cursor"] == 3
    assert (await push(db, tenant_id="tenant-a", app_name="app", client_id="c1", deltas=batch))["duplicates"] == 3
    assert await db.scalar(select(func.count()).select_from(KeepSyncDelta)) == 3
    for i in range(5):
        await push(db, tenant_id="tenant-a", app_name="app", client_id="c2", deltas=[delta(f"p{i}", entity=f"p{i}")])
    cursor = 0
    ids = []
    while True:
        page = await since(db, tenant_id="tenant-a", app_name="app", cursor=cursor, limit=2)
        if not page["deltas"]:
            break
        ids.extend(item["id"] for item in page["deltas"])
        cursor = page["next_cursor"]
    assert ids == list(range(1, 9))
    assert (await since(db, tenant_id="tenant-a", app_name="app", cursor=999))["next_cursor"] == 999


async def test_lww_ties_batch_order_and_state(db):
    await push(db, tenant_id="t", app_name="app", client_id="b", deltas=[delta("old", ts="2026-01-01T00:00:00Z", payload={"v": 1})])
    result = await push(db, tenant_id="t", app_name="app", client_id="b", deltas=[delta("new", ts="2026-01-01T00:00:01Z", payload={"v": 2})])
    assert result["superseded"] == 0
    await push(db, tenant_id="t", app_name="app", client_id="b", deltas=[delta("older", ts="2025-01-01T00:00:00Z", payload={"v": 0})])
    assert (await state(db, tenant_id="t", app_name="app", entity_id="e"))["entities"][0]["payload"] == {"v": 2}
    await push(db, tenant_id="t", app_name="app", client_id="a", deltas=[delta("z", ts="2026-01-01T00:00:02Z", payload={"v": 3}), delta("a", ts="2026-01-01T00:00:03Z", payload={"v": 4})])
    await push(db, tenant_id="t", app_name="app", client_id="a", deltas=[delta("same-b", ts="2026-01-01T00:00:04Z", payload={"v": 5})])
    await push(db, tenant_id="t", app_name="app", client_id="b", deltas=[delta("same-a", ts="2026-01-01T00:00:04Z", payload={"v": 6})])
    assert (await state(db, tenant_id="t", app_name="app", entity_id="e"))["entities"][0]["payload"] == {"v": 6}


async def test_validation_is_atomic_and_offsets_are_utc(db):
    await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[delta("ok", ts="2026-01-01T01:00:00+01:00")])
    rows_before = await db.scalar(select(func.count()).select_from(KeepSyncDelta))
    invalid = [delta("bad", ts="2026-01-01T00:00:00"), delta("op", op="nope"), {"id": "none", "entity_id": "e", "op": "upsert", "payload": None, "client_ts": "2026-01-01T00:00:00Z"}, {"id": "huge", "entity_id": "e", "op": "upsert", "payload": {"x": "a" * (256 * 1024)}, "client_ts": "2026-01-01T00:00:00Z"}]
    for item in invalid:
        with pytest.raises(KeepBadRequest):
            await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[item])
    with pytest.raises(KeepBadRequest):
        await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[delta(str(i)) for i in range(501)])
    assert await db.scalar(select(func.count()).select_from(KeepSyncDelta)) == rows_before
    item = (await since(db, tenant_id="t", app_name="app"))["deltas"][0]
    assert item["client_ts"] == "2026-01-01T00:00:00Z"


async def test_tenants_and_apps_are_isolated(db):
    await push(db, tenant_id="t1", app_name="app", client_id="c", deltas=[delta("x")])
    await push(db, tenant_id="t2", app_name="app", client_id="c", deltas=[delta("x")])
    await push(db, tenant_id="t1", app_name="other", client_id="c", deltas=[delta("x")])
    assert len((await state(db, tenant_id="t1", app_name="app"))["entities"]) == 1
    assert len((await state(db, tenant_id="t1", app_name="other"))["entities"]) == 1
    assert len((await state(db, tenant_id="t2", app_name="app"))["entities"]) == 1


@pytest.mark.parametrize("ts", ["2999-01-01T00:00:00Z", "9999-12-31T23:59:59-23:59", "2026-01-01T00:00:00"])
async def test_bad_client_ts_is_refused(db, ts):
    with pytest.raises(KeepBadRequest):
        await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[delta("x", ts=ts)])
    assert await db.scalar(select(func.count()).select_from(KeepSyncDelta)) == 0


async def test_state_pages_with_after(db):
    await push(db, tenant_id="t", app_name="app", client_id="c",
               deltas=[delta(f"d{i}", entity=f"n{i}") for i in range(5)])
    seen, after = [], None
    while True:
        page = await state(db, tenant_id="t", app_name="app", after=after, limit=2)
        seen.extend(item["entity_id"] for item in page["entities"])
        after = page["next_after"]
        if after is None:
            break
    assert seen == [f"n{i}" for i in range(5)]
    with pytest.raises(KeepBadRequest):
        await state(db, tenant_id="t", app_name="app", limit=0)


async def test_sync_payloads_count_toward_the_quota(db, monkeypatch):
    from config import get_settings
    from services.keep_storage import KeepQuotaExceeded, tenant_usage
    monkeypatch.setattr(get_settings(), "keep_storage_quota_bytes", 400)
    await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[delta("a", payload={"v": "x" * 10})])
    stored = await db.scalar(select(KeepSyncDelta.payload_bytes))
    assert stored > 0
    with pytest.raises(KeepQuotaExceeded):
        await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[delta("b", payload={"v": "y" * 400})])
    usage = await tenant_usage(db, tenant_id="t")
    assert usage["sync_bytes"] == stored and usage["used_bytes"] == stored


async def test_empty_deltas_still_cost_quota(db, monkeypatch):
    from config import get_settings
    from services.keep_storage import KeepQuotaExceeded
    monkeypatch.setattr(get_settings(), "keep_storage_quota_bytes", 300)
    await push(db, tenant_id="t", app_name="app", client_id="c", deltas=[delta("d1", op="delete")])
    stored = await db.scalar(select(KeepSyncDelta.payload_bytes))
    assert stored >= 64
    with pytest.raises(KeepQuotaExceeded):
        await push(db, tenant_id="t", app_name="app", client_id="c",
                   deltas=[delta(f"x{i}", op="delete") for i in range(5)])


async def test_sync_clients_are_capped(db, monkeypatch):
    import services.keep_sync as keep_sync
    monkeypatch.setattr(keep_sync, "MAX_CLIENTS_PER_TENANT", 2)
    for name in ("c1", "c2"):
        await push(db, tenant_id="t", app_name="app", client_id=name, deltas=[delta(name, entity=name)])
    await push(db, tenant_id="t", app_name="app", client_id="c1", deltas=[delta("again", entity="c1")])
    with pytest.raises(KeepBadRequest):
        await push(db, tenant_id="t", app_name="app", client_id="c3", deltas=[delta("c3", entity="c3")])


async def test_pages_stop_at_the_byte_budget(db, monkeypatch):
    import services.keep_sync as keep_sync
    batch = [delta(f"b{i}", entity=f"n{i}", payload={"v": "z" * 1000}) for i in range(4)]
    await push(db, tenant_id="t", app_name="app", client_id="c", deltas=batch)
    monkeypatch.setattr(keep_sync, "MAX_PAGE_BYTES", 2000)
    page = await since(db, tenant_id="t", app_name="app", cursor=0, limit=100)
    assert len(page["deltas"]) == 2
    rest = await since(db, tenant_id="t", app_name="app", cursor=page["next_cursor"], limit=100)
    assert len(rest["deltas"]) == 2
    first = await state(db, tenant_id="t", app_name="app", limit=100)
    assert len(first["entities"]) == 2 and first["next_after"] == "n1"
    second = await state(db, tenant_id="t", app_name="app", after="n1", limit=100)
    assert len(second["entities"]) == 2 and second["next_after"] is None


def test_timestamps_are_naive_utc_like_postgres_returns_them():
    # PostgreSQL hands back a timestamptz as aware; comparing that with a naive
    # parsed value raised TypeError on the second delta for an entity.
    from datetime import datetime, timezone

    from services.keep_sync import _iso, parse_client_ts

    assert KeepSyncDelta.__table__.c.client_ts.type.timezone is False
    assert parse_client_ts("2026-01-01T02:00:00+02:00").tzinfo is None
    assert _iso(datetime(2026, 1, 1, tzinfo=timezone.utc)) == "2026-01-01T00:00:00Z"
    assert _iso(datetime(2026, 1, 1)) == "2026-01-01T00:00:00Z"
