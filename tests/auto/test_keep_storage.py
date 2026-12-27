"""Tests for the Keep storage service."""

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from config import get_settings
from database import Base
from services import fga_service
from services.keep_names import KeepNameError
from services.keep_storage import (
    KeepForbidden,
    KeepNotFound,
    KeepQuotaExceeded,
    KeepTooLarge,
    LocalBackend,
    can_access,
    delete_object,
    get_object,
    list_objects,
    put_object,
    storage_path,
    tenant_usage,
)


@pytest.fixture
async def db(tmp_path, monkeypatch):
    # A file, not :memory:, so a rollback cannot hand back a fresh empty database.
    engine = create_async_engine(f"sqlite+aiosqlite:///{(tmp_path / 'keep.db').as_posix()}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    settings = get_settings()
    monkeypatch.setattr(settings, "keep_storage_dir", str(tmp_path))
    monkeypatch.setattr(settings, "keep_max_object_bytes", 8)
    monkeypatch.setattr(settings, "keep_storage_quota_bytes", 16)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session, LocalBackend(tmp_path)
    await engine.dispose()


async def test_round_trip_overwrite_list_delete_and_usage(db):
    session, backend = db
    first = await put_object(session, tenant_id="tenant-a", bucket="docs", key="a/x", data=b"one", content_type=None, user_id="tenant-a", backend=backend)
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="a/x", data=b"updated", content_type="text/plain", user_id="tenant-a", backend=backend)
    row, data = await get_object(session, tenant_id="tenant-a", bucket="docs", key="a/x", backend=backend)
    assert row.id == first.id and row.size_bytes == 7 and data == b"updated"
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="a/%_literal", data=b"x", content_type=None, user_id="tenant-a", backend=backend)
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="a/z", data=b"z", content_type=None, user_id="tenant-a", backend=backend)
    rows, cursor = await list_objects(session, tenant_id="tenant-a", bucket="docs", prefix="a/%_", limit=2)
    assert [item.key for item in rows] == ["a/%_literal"] and cursor is None
    rows, cursor = await list_objects(session, tenant_id="tenant-a", bucket="docs", prefix="a/", limit=1)
    assert cursor == rows[0].key
    rows2, _ = await list_objects(session, tenant_id="tenant-a", bucket="docs", prefix="a/", limit=1, cursor=cursor)
    assert rows2[0].key > cursor
    usage = await tenant_usage(session, tenant_id="tenant-a")
    assert usage["used_bytes"] == 9
    await delete_object(session, tenant_id="tenant-a", bucket="docs", key="a/x", backend=backend)
    with pytest.raises(KeepNotFound):
        await get_object(session, tenant_id="tenant-a", bucket="docs", key="a/x", backend=backend)


async def test_limits_names_quota_and_tenant_isolation(db):
    session, backend = db
    with pytest.raises(KeepTooLarge):
        await put_object(session, tenant_id="tenant-a", bucket="docs", key="large", data=b"123456789", content_type=None, user_id="tenant-a", backend=backend)
    with pytest.raises(KeepNameError):
        await put_object(session, tenant_id="tenant-a", bucket="Bad", key="ok", data=b"x", content_type=None, user_id="tenant-a", backend=backend)
    with pytest.raises(KeepNameError):
        await put_object(session, tenant_id="tenant-a", bucket="docs", key="../bad", data=b"x", content_type=None, user_id="tenant-a", backend=backend)
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="same", data=b"12345678", content_type=None, user_id="tenant-a", backend=backend)
    await put_object(session, tenant_id="tenant-a", bucket="other", key="full", data=b"12345678", content_type=None, user_id="tenant-a", backend=backend)
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="same", data=b"x", content_type=None, user_id="tenant-a", backend=backend)
    with pytest.raises(KeepQuotaExceeded):
        await put_object(session, tenant_id="tenant-a", bucket="other", key="nope", data=b"12345678", content_type=None, user_id="tenant-a", backend=backend)
    assert len(list((backend.root / "tenant-a").iterdir())) == 2
    await put_object(session, tenant_id="tenant-b", bucket="docs", key="same", data=b"b", content_type=None, user_id="tenant-b", backend=backend)
    assert (await get_object(session, tenant_id="tenant-a", bucket="docs", key="same", backend=backend))[1] == b"x"
    assert (await get_object(session, tenant_id="tenant-b", bucket="docs", key="same", backend=backend))[1] == b"b"
    assert "docs" not in storage_path("tenant-a", "docs", "same")
    assert len(storage_path("0" * 36, "b", "k")) <= 128


async def test_failed_commit_keeps_the_old_file(db, monkeypatch):
    session, backend = db
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="k", data=b"old", content_type=None, user_id="tenant-a", backend=backend)

    async def broken_commit():
        raise RuntimeError("db down")

    monkeypatch.setattr(session, "commit", broken_commit)
    with pytest.raises(RuntimeError):
        await put_object(session, tenant_id="tenant-a", bucket="docs", key="k", data=b"new", content_type=None, user_id="tenant-a", backend=backend)
    monkeypatch.undo()
    await session.rollback()
    assert (await get_object(session, tenant_id="tenant-a", bucket="docs", key="k", backend=backend))[1] == b"old"
    assert len(list((backend.root / "tenant-a").iterdir())) == 1


async def test_access_ranks_and_namespace(db, monkeypatch):
    session, _ = db
    calls = []
    allowed = {"read"}

    async def fake_check(*args, **kwargs):
        calls.append(kwargs)
        return (
            kwargs["namespace"] == "keep:tenant-a"
            and kwargs["object_id"] == "docs"
            and kwargs["relation"] in allowed
        )

    monkeypatch.setattr(fga_service, "check", fake_check)
    assert await can_access(session, user_id="tenant-a", tenant_id="tenant-a", bucket="docs", relation="admin")
    assert await can_access(session, user_id="stranger", tenant_id="tenant-a", bucket="docs", relation="read")
    assert not await can_access(session, user_id="stranger", tenant_id="tenant-a", bucket="docs", relation="write")
    allowed.clear()
    allowed.add("admin")
    assert await can_access(session, user_id="stranger", tenant_id="tenant-a", bucket="docs", relation="write")
    allowed.clear()
    with pytest.raises(KeepForbidden):
        await __import__("services.keep_storage", fromlist=["require_access"]).require_access(session, user_id="stranger", tenant_id="tenant-a", bucket="docs", relation="write")
    assert all(call["namespace"] == "keep:tenant-a" for call in calls)


async def test_failed_delete_commit_keeps_the_file(db, monkeypatch):
    session, backend = db
    await put_object(session, tenant_id="tenant-a", bucket="docs", key="k", data=b"keep me", content_type=None, user_id="tenant-a", backend=backend)

    async def broken_commit():
        raise RuntimeError("db down")

    monkeypatch.setattr(session, "commit", broken_commit)
    with pytest.raises(RuntimeError):
        await delete_object(session, tenant_id="tenant-a", bucket="docs", key="k", backend=backend)
    monkeypatch.undo()
    await session.rollback()
    assert (await get_object(session, tenant_id="tenant-a", bucket="docs", key="k", backend=backend))[1] == b"keep me"
