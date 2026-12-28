"""Time-bounded tuples and cursor paging (merge plan W7)."""
from datetime import UTC, datetime, timedelta, timezone

import models  # noqa: F401
import pytest
import services.fga_service as fga_svc
from database import Base
from schemas.fga import TupleWrite
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from tests.auto.test_fga_rest_admin_boundary import client_for  # noqa: F401  (fixture)

DOC = {"object_type": "doc", "object_id": "readme", "relation": "viewer", "subject_type": "user"}
NOW = datetime.now(UTC).replace(tzinfo=None)
HOUR = timedelta(hours=1)


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


async def _allowed(db, who):
    return await fga_svc.check(db, **DOC, subject_id=who)


async def test_bounds_decide_when_a_tuple_counts(db):
    await fga_svc.write_tuple(db, **DOC, subject_id="past", expires_at=NOW - HOUR)
    await fga_svc.write_tuple(db, **DOC, subject_id="future", starts_at=NOW + HOUR)
    await fga_svc.write_tuple(db, **DOC, subject_id="now", starts_at=NOW - HOUR, expires_at=NOW + HOUR)
    await db.commit()
    assert [await _allowed(db, w) for w in ("past", "future", "now")] == [False, False, True]

    active, _ = await fga_svc.read_tuples(db)
    assert [t["subject"] for t in active] == ["user:now"]
    everything, _ = await fga_svc.read_tuples(db, include_inactive=True)
    assert len(everything) == 3

    assert await fga_svc.sweep_expired(db) == 1
    await db.commit()
    everything, _ = await fga_svc.read_tuples(db, include_inactive=True)
    assert sorted(t["subject"] for t in everything) == ["user:future", "user:now"]


async def test_rewriting_replaces_the_bounds(db):
    await fga_svc.write_tuple(db, **DOC, subject_id="al", expires_at=NOW - HOUR)
    await db.commit()
    assert not await _allowed(db, "al")
    t = await fga_svc.write_tuple(db, **DOC, subject_id="al", expires_at=NOW + HOUR)
    await db.commit()
    assert await _allowed(db, "al") and t["expires_at"] == (NOW + HOUR).isoformat()
    rows, _ = await fga_svc.read_tuples(db, include_inactive=True)
    assert len(rows) == 1


async def test_backwards_bounds_are_refused(db):
    with pytest.raises(ValueError):
        await fga_svc.write_tuple(db, **DOC, subject_id="al", starts_at=NOW, expires_at=NOW)


def test_zoned_times_become_utc():
    zoned = datetime(2027, 1, 1, 12, tzinfo=timezone(timedelta(hours=-5)))
    body = TupleWrite(**DOC, subject_id="al", expires_at=zoned)
    assert body.expires_at == datetime(2027, 1, 1, 17)


async def test_cursor_walks_every_tuple_once(db):
    for i in range(5):
        await fga_svc.write_tuple(db, **DOC, subject_id=f"u{i}")
    await db.commit()
    seen, cursor, pages = [], None, 0
    while True:
        rows, cursor = await fga_svc.read_tuples(db, limit=2, cursor=cursor)
        seen += [t["subject"] for t in rows]
        pages += 1
        if cursor is None:
            break
    assert pages == 3 and sorted(seen) == [f"user:u{i}" for i in range(5)]

    rows, cursor = await fga_svc.read_tuples(db, limit=5)
    assert len(rows) == 5 and cursor is None


async def test_bad_cursor_is_refused(db):
    with pytest.raises(ValueError):
        await fga_svc.read_tuples(db, cursor="not-a-cursor")


async def test_routes(client_for):  # noqa: F811
    root = client_for("root")
    body = DOC | {"subject_id": "al", "expires_at": (NOW + HOUR).isoformat() + "Z"}
    r = await root.post("/fga/write", json=body)
    assert r.status_code == 200 and r.json()["data"]["expires_at"]
    bad = body | {"starts_at": (NOW + 2 * HOUR).isoformat()}
    assert (await root.post("/fga/write", json=bad)).status_code == 422
    r = await root.post("/fga/read", json={"limit": 1})
    assert r.status_code == 200 and "next_cursor" in r.json()["data"]
    assert (await root.post("/fga/read", json={"cursor": "%%%"})).status_code == 422
    r = await root.post("/fga/sweep-expired")
    assert r.status_code == 200 and r.json()["data"]["removed"] == 0
