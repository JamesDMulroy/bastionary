"""Audit retention service — AUDIT.SET_RETENTION, AUDIT.GET_RETENTION,
AUDIT.ARCHIVE, AUDIT.PURGE.

Retention policies live in `audit_retention_policies`. A row with
`category=NULL` is the global default; category-scoped rows override it
for commands whose code starts with that category prefix.

AUDIT.ARCHIVE copies rows older than the retention window into
`audit_log_archive` and removes them from the live table. AUDIT.PURGE
deletes permanently. Both default to dry_run=True for safety.
"""

from datetime import UTC, datetime, timedelta

from models.audit import AuditLog
from models.system_settings import AuditLogArchive, AuditRetentionPolicy
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import ValidationError
from utils.sql_like import LIKE_ESCAPE, escape_like

DEFAULT_RETENTION_DAYS = 365


async def set_retention(
    db: AsyncSession,
    retention_days: int,
    category: str | None = None,
    archive_to: str = "none",
    archive_target: str | None = None,
    updated_by: str | None = None,
) -> dict:
    """Upsert a retention policy for the given category (or global)."""
    if retention_days < 1:
        raise ValidationError("retention_days must be >= 1")
    if archive_to not in ("none", "file", "s3", "r2"):
        raise ValidationError(f"Unsupported archive_to: {archive_to}")

    stmt = select(AuditRetentionPolicy).where(AuditRetentionPolicy.category == category)
    result = await db.execute(stmt)
    policy = result.scalar_one_or_none()

    if policy is None:
        policy = AuditRetentionPolicy(
            category=category,
            retention_days=retention_days,
            archive_to=archive_to,
            archive_target=archive_target,
            updated_by=updated_by,
        )
        db.add(policy)
    else:
        policy.retention_days = retention_days
        policy.archive_to = archive_to
        policy.archive_target = archive_target
        policy.updated_by = updated_by

    await db.flush()
    return _to_dict(policy)


async def get_retention(
    db: AsyncSession,
    category: str | None = None,
) -> dict:
    """Return either a specific policy or all policies plus effective default."""
    if category is not None:
        result = await db.execute(
            select(AuditRetentionPolicy).where(AuditRetentionPolicy.category == category)
        )
        policy = result.scalar_one_or_none()
        if policy is None:
            return {
                "category": category,
                "retention_days": DEFAULT_RETENTION_DAYS,
                "archive_to": "none",
                "source": "default",
            }
        return {**_to_dict(policy), "source": "policy"}

    # Return everything plus row-count estimate
    result = await db.execute(select(AuditRetentionPolicy))
    policies = [_to_dict(p) for p in result.scalars().all()]

    count_result = await db.execute(select(func.count(AuditLog.id)))
    live_count = count_result.scalar() or 0

    archive_result = await db.execute(select(func.count(AuditLogArchive.id)))
    archived_count = archive_result.scalar() or 0

    return {
        "policies": policies,
        "default_retention_days": DEFAULT_RETENTION_DAYS,
        "live_row_count": live_count,
        "archived_row_count": archived_count,
    }


async def archive_audit(
    db: AsyncSession,
    older_than_days: int | None = None,
    category: str | None = None,
    dry_run: bool = True,
    max_rows: int = 10000,
) -> dict:
    """Move rows older than the retention window into the archive table."""
    days = older_than_days
    if days is None:
        days = await _effective_retention_days(db, category)
    cutoff = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=days)

    stmt = select(AuditLog).where(AuditLog.created_at < cutoff)
    if category:
        stmt = stmt.where(AuditLog.command.like(f"{escape_like(category)}.%", escape=LIKE_ESCAPE))
    stmt = stmt.limit(max_rows)

    result = await db.execute(stmt)
    rows = result.scalars().all()

    plan = {
        "cutoff": cutoff.isoformat(),
        "retention_days": days,
        "category": category,
        "dry_run": dry_run,
        "candidate_rows": len(rows),
        "archived_rows": 0,
    }

    if dry_run or not rows:
        return plan

    for row in rows:
        archived = AuditLogArchive(
            id=row.id,
            user_id=row.user_id,
            team_id=row.team_id,
            command=row.command,
            params=row.params,
            result=row.result,
            error_message=row.error_message,
            ip_address=row.ip_address,
            user_agent=row.user_agent,
            created_at=row.created_at,
        )
        db.add(archived)
        await db.delete(row)
        plan["archived_rows"] += 1

    await db.flush()
    return plan


async def purge_audit(
    db: AsyncSession,
    older_than_days: int | None = None,
    category: str | None = None,
    include_archive: bool = False,
    confirm_token: str = "",
    dry_run: bool = True,
) -> dict:
    """Permanently delete audit rows older than the retention window."""
    if not confirm_token:
        raise ValidationError("confirm_token is required for AUDIT.PURGE")

    days = older_than_days
    if days is None:
        days = await _effective_retention_days(db, category)
    cutoff = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=days)

    # Count candidates
    count_stmt = select(func.count(AuditLog.id)).where(AuditLog.created_at < cutoff)
    if category:
        count_stmt = count_stmt.where(AuditLog.command.like(f"{escape_like(category)}.%", escape=LIKE_ESCAPE))
    live_count_result = await db.execute(count_stmt)
    live_candidates = live_count_result.scalar() or 0

    archive_candidates = 0
    if include_archive:
        a_stmt = select(func.count(AuditLogArchive.id)).where(AuditLogArchive.created_at < cutoff)
        if category:
            a_stmt = a_stmt.where(AuditLogArchive.command.like(f"{escape_like(category)}.%", escape=LIKE_ESCAPE))
        archive_count_result = await db.execute(a_stmt)
        archive_candidates = archive_count_result.scalar() or 0

    plan = {
        "cutoff": cutoff.isoformat(),
        "retention_days": days,
        "category": category,
        "include_archive": include_archive,
        "dry_run": dry_run,
        "live_candidates": live_candidates,
        "archive_candidates": archive_candidates,
        "deleted_live": 0,
        "deleted_archive": 0,
    }

    if dry_run:
        return plan

    # Destructive path — only executed when caller explicitly opts in.
    live_del = delete(AuditLog).where(AuditLog.created_at < cutoff)
    if category:
        live_del = live_del.where(AuditLog.command.like(f"{escape_like(category)}.%", escape=LIKE_ESCAPE))
    live_result = await db.execute(live_del)
    plan["deleted_live"] = live_result.rowcount or 0

    if include_archive:
        arch_del = delete(AuditLogArchive).where(AuditLogArchive.created_at < cutoff)
        if category:
            arch_del = arch_del.where(AuditLogArchive.command.like(f"{escape_like(category)}.%", escape=LIKE_ESCAPE))
        arch_result = await db.execute(arch_del)
        plan["deleted_archive"] = arch_result.rowcount or 0

    await db.flush()
    return plan


async def _effective_retention_days(db: AsyncSession, category: str | None) -> int:
    if category:
        result = await db.execute(
            select(AuditRetentionPolicy).where(AuditRetentionPolicy.category == category)
        )
        policy = result.scalar_one_or_none()
        if policy:
            return policy.retention_days

    result = await db.execute(
        select(AuditRetentionPolicy).where(AuditRetentionPolicy.category.is_(None))
    )
    policy = result.scalar_one_or_none()
    if policy:
        return policy.retention_days

    return DEFAULT_RETENTION_DAYS


def _to_dict(policy: AuditRetentionPolicy) -> dict:
    return {
        "id": policy.id,
        "category": policy.category,
        "retention_days": policy.retention_days,
        "archive_to": policy.archive_to,
        "archive_target": policy.archive_target,
        "updated_at": policy.updated_at.isoformat() if policy.updated_at else None,
        "updated_by": policy.updated_by,
    }
