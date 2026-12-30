"""Two requests that read and then write at the same time both succeed on SQLite.

The quick start runs on SQLite. A transaction that read first and then wrote
failed at once with "database is locked" if another request wrote in
between, and the consent page sends overlapping requests during sign-in.
"""

import asyncio

import pytest
from database import create_database_engine
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker


@pytest.fixture
async def maker(tmp_path):
    engine = create_database_engine("sqlite+aiosqlite:///" + str(tmp_path / "c.sqlite"))
    async with engine.begin() as c:
        await c.execute(text("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)"))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def test_read_then_write_after_another_commit(maker):
    async with maker() as first, maker() as second:
        await first.execute(text("SELECT count(*) FROM t"))
        await second.execute(text("SELECT count(*) FROM t"))
        await second.execute(text("INSERT INTO t (v) VALUES ('second')"))
        await second.commit()
        await first.execute(text("INSERT INTO t (v) VALUES ('first')"))
        await first.commit()
    async with maker() as s:
        assert (await s.execute(text("SELECT count(*) FROM t"))).scalar() == 2


async def test_a_writer_waits_for_the_other_instead_of_failing(maker):
    async def write(name, hold):
        async with maker() as s:
            await s.execute(text("SELECT count(*) FROM t"))
            await s.execute(text("INSERT INTO t (v) VALUES (:v)"), {"v": name})
            await asyncio.sleep(hold)
            await s.commit()

    await asyncio.gather(*(write(f"w{i}", 0.05) for i in range(6)))
    async with maker() as s:
        assert (await s.execute(text("SELECT count(*) FROM t"))).scalar() == 6


async def test_rollback_undoes_the_write(maker):
    async with maker() as s:
        await s.execute(text("INSERT INTO t (v) VALUES ('gone')"))
        await s.rollback()
    async with maker() as s:
        assert (await s.execute(text("SELECT count(*) FROM t"))).scalar() == 0


async def test_savepoint_stays_inside_the_outer_transaction(maker):
    async with maker() as s:
        await s.execute(text("INSERT INTO t (v) VALUES ('outer')"))
        nested = await s.begin_nested()
        await s.execute(text("INSERT INTO t (v) VALUES ('inner')"))
        await nested.rollback()
        await s.rollback()
    async with maker() as s:
        assert (await s.execute(text("SELECT count(*) FROM t"))).scalar() == 0
