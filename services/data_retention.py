"""Data retention — automated purge of old audit logs, sessions, and expired data."""

from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, select, func

from models.user import Session
from models.audit import AuditLog


# Default retention periods
AUDIT_LOG_RETENTION_DAYS = 90
SESSION_RETENTION_DAYS = 60
EXPIRED_LICENSE_RETENTION_DAYS = 365


async def purge_old_audit_logs(db: AsyncSession, retention_days: int = AUDIT_LOG_RETENTION_DAYS) -> int:
    """Delete audit log entries older than retention period."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=retention_days)
    result = await db.execute(
        delete(AuditLog).where(AuditLog.created_at < cutoff)
    )
    await db.flush()
    return result.rowcount


async def purge_old_sessions(db: AsyncSession, retention_days: int = SESSION_RETENTION_DAYS) -> int:
    """Delete revoked/expired sessions older than retention period."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=retention_days)
    result = await db.execute(
        delete(Session).where(
            Session.revoked == True,
            Session.created_at < cutoff,
        )
    )
    await db.flush()
    return result.rowcount


async def get_retention_stats(db: AsyncSession) -> dict:
    """Get statistics about data eligible for retention purge."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    audit_cutoff = now - timedelta(days=AUDIT_LOG_RETENTION_DAYS)
    audit_result = await db.execute(
        select(func.count(AuditLog.id)).where(AuditLog.created_at < audit_cutoff)
    )
    audit_purgeable = audit_result.scalar() or 0

    session_cutoff = now - timedelta(days=SESSION_RETENTION_DAYS)
    session_result = await db.execute(
        select(func.count(Session.id)).where(
            Session.revoked == True,
            Session.created_at < session_cutoff,
        )
    )
    session_purgeable = session_result.scalar() or 0

    return {
        "audit_logs_purgeable": audit_purgeable,
        "sessions_purgeable": session_purgeable,
        "audit_retention_days": AUDIT_LOG_RETENTION_DAYS,
        "session_retention_days": SESSION_RETENTION_DAYS,
    }
