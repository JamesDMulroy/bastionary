"""The FGA change feed and consistency tokens (merge plan W8).

Every tuple write, delete and expiry sweep, and every model put or rollback,
adds one change row in the same transaction. Its sequence is handed back as an
opaque consistency token, and GET /fga/changes resumes from any token.
"""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from authz_engine.persistence import ChangeEvent
from database import Base
import services.fga_changes as changes
import services.fga_service as fga_svc

from tests.auto.test_fga_rest_admin_boundary import client_for  # noqa: F401  (fixture)
from tests.auto.test_fga_model_routes import DSL_V1, DSL_V2, env  # noqa: F401  (fixture)

DOC = dict(object_type="doc", object_id="readme", relation="viewer", subject_type="user")
NOW = datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


async def _ops(db, **filters):
    data = await changes.page(db, **filters)
    return [c["op"] for c in data["changes"]], data["next_token"]


def test_tokens_round_trip_and_bad_ones_decode_to_none():
    assert changes.decode_token(changes.encode_token(42)) == 42
    for bad in (None, "", "bct_", "bct_%%%", "xyz_MQ", changes.TOKEN_PREFIX + "LTE"):
        assert changes.decode_token(bad) is None


async def test_write_delete_and_sweep_each_leave_a_change(db):
    assert await changes.current_token(db) == changes.encode_token(0)
    await fga_svc.write_tuple(db, **DOC, subject_id="al", created_by="u1")
    await fga_svc.write_tuple(db, **DOC, subject_id="bo", expires_at=NOW - timedelta(hours=1))
    assert await fga_svc.delete_tuple(db, **DOC, subject_id="al", actor="u1")
    assert not await fga_svc.delete_tuple(db, **DOC, subject_id="nobody")
    assert await fga_svc.sweep_expired(db, actor="u1") == 1
    assert await fga_svc.sweep_expired(db) == 0
    await db.commit()

    ops, token = await _ops(db)
    assert ops == ["write", "write", "delete", "sweep"]
    assert token == await changes.current_token(db)
    feed = (await changes.page(db))["changes"]
    assert feed[0]["target"] == "doc:readme#viewer@user:al" and feed[0]["actor"] == "u1"
    assert feed[3]["target"] == "1 expired"


async def test_feed_resumes_after_a_token_and_filters(db):
    await fga_svc.write_tuple(db, **DOC, subject_id="al")
    await db.commit()
    first = await changes.current_token(db)
    await fga_svc.write_tuple(db, **DOC, subject_id="bo", namespace="acme")
    await changes.record(db, namespace="acme", entity="model", op="put")
    await db.commit()

    assert (await _ops(db, since=first))[0] == ["write", "put"]
    assert (await _ops(db, since=first, entity="model"))[0] == ["put"]
    assert (await _ops(db, namespace="default"))[0] == ["write"]
    ops, token = await _ops(db, since=await changes.current_token(db))
    assert ops == [] and token == await changes.current_token(db)
    with pytest.raises(ValueError):
        await changes.page(db, since="bct_not-a-number")


async def test_prune_keeps_the_newest_change(db):
    for who in ("a", "b", "c"):
        await fga_svc.write_tuple(db, **DOC, subject_id=who)
    await db.execute(update(ChangeEvent).values(ts=NOW - timedelta(days=90)))
    await db.commit()
    token = await changes.current_token(db)
    assert await changes.prune(db) == 2
    await db.commit()
    assert await changes.current_token(db) == token
    assert len((await db.execute(select(ChangeEvent))).scalars().all()) == 1


async def test_a_rolled_back_write_leaves_no_change(db):
    await fga_svc.write_tuple(db, **DOC, subject_id="al")
    await db.rollback()
    assert (await _ops(db))[0] == []


async def test_routes_return_tokens_and_serve_the_feed(client_for):  # noqa: F811
    root = client_for("root")
    r = await root.post("/fga/write", json=DOC | {"subject_id": "al"})
    token = r.json()["data"]["consistency_token"]
    assert changes.decode_token(token) == 1
    r = await root.post("/fga/delete", json=DOC | {"subject_id": "al"})
    assert changes.decode_token(r.json()["data"]["consistency_token"]) == 2
    r = await root.post("/fga/sweep-expired")
    assert r.json()["data"]["changes_pruned"] == 0

    feed = (await root.get("/fga/changes", params={"since": token})).json()["data"]
    assert [c["op"] for c in feed["changes"]] == ["delete"]
    assert changes.decode_token(feed["next_token"]) == 2
    assert (await root.get("/fga/changes", params={"since": "junk"})).status_code == 422
    assert (await root.get("/fga/changes", params={"entity": "nope"})).status_code == 422
    assert (await root.get("/fga/changes", params={"limit": 0})).status_code == 422


async def test_model_put_and_rollback_are_changes(env):  # noqa: F811
    make, factory, _ = env
    root = make("root")
    r = await root.put("/fga/model", json={"dsl": DSL_V1, "notes": "first"})
    assert changes.decode_token(r.json()["data"]["consistency_token"]) == 1
    assert (await root.put("/fga/model", json={"dsl": DSL_V2})).status_code == 200
    versions = (await root.get("/fga/model/versions")).json()["data"]["versions"]
    oldest = versions[-1]["seq"]
    assert (await root.post("/fga/model/rollback", json={"version": oldest})).status_code == 200
    async with factory() as db:
        ops, _ = await _ops(db, entity="model")
    assert ops == ["put", "put", "rollback"]
