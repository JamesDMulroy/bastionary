"""GDPR service — data export, anonymization, retention, purge."""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, update

from models.user import User, Session
from models.audit import AuditLog
from models.consent import UserConsent
from models.compliance import DataProcessingAgreementAcceptance, DataProcessingAgreement
from utils.errors import NotFoundError

logger = logging.getLogger("bastion.gdpr")

# Default retention period in days
DEFAULT_RETENTION_DAYS = 365


async def export_user_data(db: AsyncSession, user_id: str) -> dict:
    """Export all PII and associated records for a user (GDPR data portability)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", str(user_id))

    # Collect sessions
    sess_result = await db.execute(
        select(Session).where(Session.user_id == user_id)
    )
    sessions = sess_result.scalars().all()

    # Collect audit log entries
    audit_result = await db.execute(
        select(AuditLog).where(AuditLog.user_id == user_id)
    )
    audit_entries = audit_result.scalars().all()

    consent_result = await db.execute(
        select(UserConsent).where(UserConsent.user_id == user_id).order_by(UserConsent.granted_at.desc())
    )
    consents = consent_result.scalars().all()

    dpa_rows = (
        await db.execute(
            select(DataProcessingAgreementAcceptance, DataProcessingAgreement.version)
            .join(DataProcessingAgreement, DataProcessingAgreement.id == DataProcessingAgreementAcceptance.dpa_id)
            .where(DataProcessingAgreementAcceptance.accepted_by_user_id == user_id)
            .order_by(DataProcessingAgreementAcceptance.accepted_at.desc())
        )
    ).all()

    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "display_name": user.display_name,
            "avatar_url": user.avatar_url,
            "is_active": user.is_active,
            "email_verified": user.email_verified,
            "oauth_provider": user.oauth_provider,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
        },
        "sessions": [
            {
                "id": s.id,
                "ip_address": s.ip_address,
                "device_info": s.device_info,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sessions
        ],
        "consents": [
            {
                "consent_code": c.consent_code,
                "version": c.version_at_grant,
                "granted": c.granted,
                "ip_address": c.ip_address,
                "granted_at": c.granted_at.isoformat() if c.granted_at else None,
                "withdrawn_at": c.withdrawn_at.isoformat() if c.withdrawn_at else None,
            }
            for c in consents
        ],
        "dpa_acceptances": [
            {
                "dpa_version": version,
                "team_id": acceptance.team_id,
                "accepted_at": acceptance.accepted_at.isoformat() if acceptance.accepted_at else None,
                "ip_address": acceptance.ip_address,
            }
            for acceptance, version in dpa_rows
        ],
        "audit_log_count": len(audit_entries),
    }


async def anonymize_user(db: AsyncSession, user_id: str) -> dict:
    # covers: BAS-032 BAS-033
    try:
        return await _anonymize_user_impl(db, user_id)
    except BaseException:
        # Erasure owns its commit boundary; a late audit/commit failure must
        # roll back the user, sessions, event and chain-head advance together.
        await db.rollback()
        raise


async def _anonymize_user_impl(db: AsyncSession, user_id: str) -> dict:
    """Anonymize PII for a user (GDPR right to erasure)."""
    # covers: BAS-032
    result = await db.execute(select(User).where(User.id == user_id).with_for_update())
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", str(user_id))

    before_active = bool((await db.execute(
        select(User.is_active).where(User.id == user_id)
    )).scalar_one())
    before_sessions = int((await db.execute(
        select(func.count(Session.id)).where(
            Session.user_id == user_id, Session.revoked == False,
        )
    )).scalar_one())

    anon_id = user.id[:8]
    user.email = f"deleted-{anon_id}@anonymized.local"
    user.username = f"deleted-{anon_id}"
    user.display_name = "Deleted User"
    user.avatar_url = None
    user.password_hash = ""
    user.mfa_secret = None
    user.mfa_enabled = False
    user.oauth_provider = None
    user.oauth_id = None
    user.is_active = False
    user.email_verified = False

    # Revoke all sessions
    await db.execute(
        update(Session)
        .where(Session.user_id == user_id)
        .values(revoked=True)
    )

    await db.flush()
    from services.security_audit import record_event
    await record_event(
        "account.erased", db=db, subject_user_id=str(user_id),
        before={"is_active": before_active, "unrevoked_sessions": before_sessions},
        after={"is_active": False, "unrevoked_sessions": 0},
    )
    await db.commit()
    logger.info("user_anonymized user_id=%s", user_id)
    return {"anonymized": True, "user_id": user_id}


async def get_data_retention_policy() -> dict:
    """Return the current data retention policy."""
    return {
        "retention_days": DEFAULT_RETENTION_DAYS,
        "session_redaction_after_days": DEFAULT_RETENTION_DAYS,
        "audit_log_retained_by_policy": True,
        "consent_history_retained": True,
    }


async def purge_expired_data(db: AsyncSession) -> dict:
    """Redact PII from expired revoked sessions older than the retention period.

    Audit-log entries are intentionally NOT purged here: they form a SHA-256
    hash chain (see services/audit.py) where each row's integrity_hash depends
    on its predecessor, so deleting or mutating historical rows would break the
    chain and defeat tamper-evidence. Audit retention is governed separately
    (see get_data_retention_policy() -> audit_log_retained_by_policy=True).
    Only session IP/device PII is cleared here.
    """
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=DEFAULT_RETENTION_DAYS)

    # Redact PII from old revoked sessions (ip_address + device_info)
    sess_result = await db.execute(
        update(Session)
        .where(Session.created_at < cutoff, Session.revoked == True)
        .values(ip_address=None, device_info=None)
    )
    sessions_purged = sess_result.rowcount

    await db.flush()
    logger.info("purge_expired sessions_purged=%d cutoff=%s", sessions_purged, cutoff.isoformat())
    return {"purged_sessions": sessions_purged, "cutoff": cutoff.isoformat()}
