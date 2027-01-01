"""audit_log keeps who, what and which request, and a sealed entry cannot change (audit 3.19)."""

import pathlib
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from database import Base, register_models
from models.audit import AUDIT_LOG_SQLITE_TRIGGER, AuditLog
from services.audit import log_command
from services.security_audit import current_security_scope
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

MIGRATION = pathlib.Path(__file__).resolve().parents[2] / "app/alembic/versions/a917fa0a2026_audit_log_correlation_append_only.py"


@pytest_asyncio.fixture
async def sessions(tmp_path):
    register_models()
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "audit.sqlite"), poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.mark.asyncio
async def test_entry_carries_request_id_and_target(sessions):
    token = current_security_scope.set({"state": {"security_request_id": "req-123"}})
    try:
        async with sessions() as db:
            entry = await log_command(db, "USER.UPDATE", "success", target_type="user", target_id="u-9")
            await db.commit()
    finally:
        current_security_scope.reset(token)
    async with sessions() as db:
        row = (await db.execute(select(AuditLog).where(AuditLog.id == entry.id))).scalar_one()
    assert (row.correlation_id, row.target_type, row.target_id) == ("req-123", "user", "u-9")
    assert row.integrity_hash


@pytest.mark.asyncio
async def test_sealed_entry_cannot_change(sessions):
    async with sessions() as db:
        eid = (await log_command(db, "AUTH.LOGIN", "success")).id
        await db.commit()
        db.expunge_all()
        with pytest.raises(DBAPIError, match="immutable"):
            async with db.begin_nested():
                await db.execute(update(AuditLog).where(AuditLog.id == eid).values(result="denied"))
        await db.rollback()
        result = (await db.execute(select(AuditLog.result).where(AuditLog.id == eid))).scalar_one()
        assert result == "success"


@pytest.mark.asyncio
async def test_retention_can_still_delete_old_entries(sessions):
    async with sessions() as db:
        await log_command(db, "AUTH.LOGIN", "success")
        await db.commit()
        cutoff = datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1)
        gone = await db.execute(delete(AuditLog).where(AuditLog.created_at < cutoff))
        await db.commit()
        assert gone.rowcount == 1


def test_migration_uses_the_model_sql():
    text = MIGRATION.read_text(encoding="utf-8")
    assert "AUDIT_LOG_SQLITE_TRIGGER" in text and "AUDIT_LOG_PG_TRIGGERS" in text
    assert 'down_revision: Union[str, None] = "a916fa0a2026"' in text
    assert "OLD.integrity_hash IS NOT NULL" in AUDIT_LOG_SQLITE_TRIGGER


def test_admin_reset_keeps_the_audit_trail():
    src = (MIGRATION.parents[2] / "routers/admin_extended.py").read_text(encoding="utf-8")
    assert "DELETE FROM audit_log" not in src
