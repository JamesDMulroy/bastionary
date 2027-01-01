"""An Idempotency-Key on a mutating /execute command replays the first success
for the same caller and command for 24 hours, and then protects again."""
import asyncio
from datetime import timedelta

import models  # noqa: F401  (registers every table)
import pytest
from database import Base
from models.execute_idempotency_key import ExecuteIdempotencyKey
from routers import execute
from services import idempotency_store as store
from sqlalchemy import update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from starlette.datastructures import Headers
from utils.errors import ValidationError

OK = {"success": True, "data": {"id": "u1"}}


@pytest.fixture
def run(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'idem.db'}", poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    asyncio.run(setup())

    def go(fn):
        async def body():
            async with factory() as db:
                out = await fn(db)
                await db.commit()
                return out
        return asyncio.run(body())
    return go


def test_replay_is_per_key_caller_and_command(run):
    run(lambda db: store.idempotency_store(db, "k1", "user-a", "USER.CREATE", OK))
    assert run(lambda db: store.idempotency_get(db, "k1", "user-a", "USER.CREATE")) == OK
    assert run(lambda db: store.idempotency_get(db, "k1", "user-b", "USER.CREATE")) is None
    assert run(lambda db: store.idempotency_get(db, "k1", "user-a", "USER.DELETE")) is None
    assert run(lambda db: store.idempotency_get(db, "k2", "user-a", "USER.CREATE")) is None


def test_first_success_wins(run):
    run(lambda db: store.idempotency_store(db, "k1", "user-a", "USER.CREATE", OK))
    run(lambda db: store.idempotency_store(db, "k1", "user-a", "USER.CREATE", {"success": True, "data": {}}))
    assert run(lambda db: store.idempotency_get(db, "k1", "user-a", "USER.CREATE")) == OK


def test_expired_key_is_replaced_not_left_blocking(run):
    run(lambda db: store.idempotency_store(db, "k1", "user-a", "USER.CREATE", OK))

    async def age(db):
        old = store._naive_utc_now() - timedelta(seconds=store.IDEMPOTENCY_TTL_SECONDS + 60)
        await db.execute(update(ExecuteIdempotencyKey).values(created_at=old))
    run(age)
    assert run(lambda db: store.idempotency_get(db, "k1", "user-a", "USER.CREATE")) is None
    fresh = {"success": True, "data": {"id": "u2"}}
    run(lambda db: store.idempotency_store(db, "k1", "user-a", "USER.CREATE", fresh))
    assert run(lambda db: store.idempotency_get(db, "k1", "user-a", "USER.CREATE")) == fresh


def test_key_header_is_read_case_insensitively_and_capped():
    assert store.idempotency_key_from(Headers({"Idempotency-Key": "abc"})) == "abc"
    assert store.idempotency_key_from(Headers({})) is None
    with pytest.raises(ValidationError):
        store.idempotency_key_from(Headers({"idempotency-key": "x" * 256}))


def test_read_only_commands_are_not_cached():
    assert not execute._is_mutating_command("USER.GET")
    assert not execute._is_mutating_command("USER.LIST")
    assert execute._is_mutating_command("USER.CREATE")
