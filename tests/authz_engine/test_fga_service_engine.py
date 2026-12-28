"""FGA.CHECK and FGA.EXPLAIN answer through the authorization engine.

They keep their old signatures and result shapes, read through the caller's
session without committing it, and agree with each other.
"""
from datetime import UTC, datetime, timedelta

import pytest
from authz_engine.persistence import RelationTuple, SqlAlchemyStore
from services import fga_explain, fga_service
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

ARGS = {"object_type": "doc", "object_id": "readme", "relation": "viewer",
            "subject_type": "user", "subject_id": "al"}


@pytest.fixture
async def db():
    sa_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    await SqlAlchemyStore(None).create_all(sa_engine)
    async with async_sessionmaker(sa_engine, expire_on_commit=False)() as session:
        yield session
    await sa_engine.dispose()


def _row(obj, relation, subject, subject_relation=None, **extra):
    object_type, object_id = obj.split(":")
    subject_type, subject_id = subject.split(":")
    return RelationTuple(namespace="default", object_type=object_type, object_id=object_id,
                         relation=relation, subject_type=subject_type, subject_id=subject_id,
                         subject_relation=subject_relation, **extra)


async def test_direct_tuple_allows_and_explain_agrees(db):
    assert not await fga_service.check(db, **ARGS)
    db.add(_row("doc:readme", "viewer", "user:al"))
    await db.flush()
    assert await fga_service.check(db, **ARGS)
    out = await fga_explain.explain_check(db, **ARGS)
    assert out["allowed"] is True
    assert out["object"] == "doc:readme" and out["subject"] == "user:al"
    assert out["trace"] and set(out["trace"][0]) == {"depth", "step", "kind", "matched"}


async def test_subject_set_is_followed(db):
    db.add(_row("doc:readme", "viewer", "group:eng", subject_relation="member"))
    db.add(_row("group:eng", "member", "user:al"))
    await db.flush()
    assert await fga_service.check(db, **ARGS)
    assert not await fga_service.check(db, **{**ARGS, "subject_id": "bo"})


async def test_expired_tuple_no_longer_allows(db):
    db.add(_row("doc:readme", "viewer", "user:al",
                expires_at=datetime.now(UTC).replace(tzinfo=None) - timedelta(minutes=1)))
    await db.flush()
    assert not await fga_service.check(db, **ARGS)
    assert (await fga_explain.explain_check(db, **ARGS))["allowed"] is False


async def test_namespaces_are_separate(db):
    db.add(_row("doc:readme", "viewer", "user:al"))
    await db.flush()
    assert not await fga_service.check(db, **ARGS, namespace="other")


async def test_check_does_not_commit_the_callers_session(db):
    db.add(_row("doc:readme", "viewer", "user:al"))
    await db.flush()
    await fga_service.check(db, **ARGS)
    assert db.in_transaction()
    await db.rollback()
    assert not await fga_service.check(db, **ARGS)
