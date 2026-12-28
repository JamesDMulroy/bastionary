"""Transactional producers and streaming scanner for CA-01 security alerts."""
# covers: BAS-037
from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from models.mail_delivery import MailDeliveryJob
from models.security_alert import SecurityAlertCursor, SecurityAlertGroup
from models.security_audit import SecurityAuditEntry
from models.user import Session, User
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from services.account_lockout import LOCKOUT_DURATION_MINUTES, MAX_FAILED_ATTEMPTS
from services.mail_delivery import utc_now, utc_text

_ELIGIBLE_KINDS = ("http.denied", "token.refresh.refused", "api.refusal.reported")
_EXPECTED_REASONS = ("AUTHORIZATION_PENDING", "SLOW_DOWN")
_UNKNOWN_SOURCE_KEY = hashlib.sha256(b"UNKNOWN_SOURCE").hexdigest()


def _canonical_uuid(value: str) -> str:
    # covers: BAS-037
    if not isinstance(value, str):
        raise ValueError("invalid_security_alert_identifier")
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError("invalid_security_alert_identifier") from exc
    return str(parsed)


async def _enqueue_security_notice(db: AsyncSession, kind: str, key: str, user_id: str | None,
                                   provider: str, now: Callable[[], datetime]) -> MailDeliveryJob:
    # covers: BAS-037
    instant = utc_text(now())
    values = {"id": str(uuid.uuid4()), "kind": kind, "user_id": user_id, "provider": provider,
                  "idempotency_key": key, "created_at_utc": instant, "next_attempt_at_utc": instant,
                  "status": "pending", "reason_code": None, "provider_message_id": None}
    dialect = db.bind.dialect.name if db.bind is not None else ""
    if dialect == "postgresql":
        stmt = pg_insert(MailDeliveryJob).values(**values).on_conflict_do_nothing(
            index_elements=["idempotency_key"]).returning(MailDeliveryJob.id)
    elif dialect == "sqlite":
        stmt = sqlite_insert(MailDeliveryJob).values(**values).on_conflict_do_nothing(
            index_elements=["idempotency_key"]).returning(MailDeliveryJob.id)
    else:
        raise RuntimeError("mail_queue_requires_postgresql_or_sqlite")
    created_id = (await db.execute(stmt)).scalar_one_or_none()
    query = select(MailDeliveryJob).where(MailDeliveryJob.idempotency_key == key)
    if created_id is None:
        query = query.with_for_update()
    return (await db.execute(query)).scalar_one()


async def enqueue_privileged_signin(db: AsyncSession, user_id: str, session_id: str) -> MailDeliveryJob | None:
    # covers: BAS-037
    """Queue an alert only for an active platform superadmin's committed-session path."""
    canonical_user_id, canonical_session_id = _canonical_uuid(user_id), _canonical_uuid(session_id)
    result = await db.execute(select(User).where(User.id == canonical_user_id).with_for_update()
                              .execution_options(populate_existing=True))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active or not user.is_superadmin:
        return None
    session_result = await db.execute(select(Session.id).where(
        Session.id == canonical_session_id, Session.user_id == canonical_user_id))
    if session_result.scalar_one_or_none() is None:
        return None
    from config import get_settings
    provider = (get_settings().email_provider or "smtp").lower()
    return await _enqueue_security_notice(db, "security_privileged_signin",
        f"security_signin/{canonical_session_id}", canonical_user_id, provider, utc_now)


async def enqueue_privileged_stateless_signin(db: AsyncSession, user_id: str, correlation_id: str,
                                               source: str) -> MailDeliveryJob | None:
    # covers: BAS-037
    """Queue an alert after a validated stateless primary sign-in."""
    if source not in ("email_otp", "device_grant", "oidc_code"):
        raise ValueError("invalid_security_alert_source")
    canonical_user_id, canonical_correlation_id = _canonical_uuid(user_id), _canonical_uuid(correlation_id)
    result = await db.execute(select(User).where(User.id == canonical_user_id).with_for_update()
                              .execution_options(populate_existing=True))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active or not user.is_superadmin:
        return None
    from config import get_settings
    provider = (get_settings().email_provider or "smtp").lower()
    return await _enqueue_security_notice(db, "security_privileged_signin",
        f"security_signin/{source}/{canonical_correlation_id}", canonical_user_id, provider, utc_now)


def _parse_aware(value: str) -> datetime:
    # covers: BAS-037
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("security_alert_time_must_be_aware")
    return parsed.astimezone(UTC)


async def process_denial_event(session_factory: Any) -> bool:
    # covers: BAS-037
    """Checkpoint one ordered audit event and any resulting notice atomically."""
    async with session_factory() as db:
        if db.bind is None or db.bind.dialect.name != "postgresql":
            raise RuntimeError("security_alert_consumer_requires_postgresql")
        cursor = (await db.execute(select(SecurityAlertCursor).where(SecurityAlertCursor.id == 1)
                                   .with_for_update(skip_locked=True))).scalar_one_or_none()
        if cursor is None:
            exists = (await db.execute(select(SecurityAlertCursor.id).where(
                SecurityAlertCursor.id == 1))).scalar_one_or_none()
            await db.rollback()
            if exists is not None:
                return False
            raise RuntimeError("security_alert_cursor_missing")
        entry = (await db.execute(select(SecurityAuditEntry).where(
            SecurityAuditEntry.id > cursor.last_event_id).order_by(SecurityAuditEntry.id).limit(1))).scalars().first()
        if entry is None:
            await db.rollback()
            return False
        event_time = _parse_aware(entry.event_time_utc)
        if entry.event_kind in _ELIGIBLE_KINDS and entry.reason_code not in _EXPECTED_REASONS:
            since = utc_text(event_time - timedelta(minutes=LOCKOUT_DURATION_MINUTES))
            through = entry.event_time_utc
            count = (await db.execute(select(func.count(func.distinct(SecurityAuditEntry.request_id))).where(
                SecurityAuditEntry.id > cursor.start_event_id,
                SecurityAuditEntry.id <= entry.id,
                SecurityAuditEntry.event_kind.in_(_ELIGIBLE_KINDS),
                or_(SecurityAuditEntry.reason_code.is_(None),
                    SecurityAuditEntry.reason_code.notin_(_EXPECTED_REASONS)),
                SecurityAuditEntry.event_time_utc >= since,
                SecurityAuditEntry.event_time_utc <= through,
                SecurityAuditEntry.source_ip.is_(None) if entry.source_ip is None else
                    SecurityAuditEntry.source_ip == entry.source_ip,
            ))).scalar_one()
            if count >= MAX_FAILED_ATTEMPTS:
                group_key = _UNKNOWN_SOURCE_KEY if entry.source_ip is None else hashlib.sha256(
                    entry.source_ip.encode("utf-8")).hexdigest()
                group = (await db.execute(select(SecurityAlertGroup).where(
                    SecurityAlertGroup.group_key == group_key))).scalar_one_or_none()
                prior = _parse_aware(group.last_alert_event_time_utc) if group and group.last_alert_event_time_utc else None
                if prior is None or event_time >= prior + timedelta(minutes=LOCKOUT_DURATION_MINUTES):
                    from config import get_settings
                    provider = (get_settings().email_provider or "smtp").lower()
                    await _enqueue_security_notice(db, "security_repeated_denial",
                        f"security_denial/{entry.event_id}", None, provider, utc_now)
                    if group is None:
                        group = SecurityAlertGroup(group_key=group_key,
                                                   last_alert_event_time_utc=entry.event_time_utc)
                        db.add(group)
                    else:
                        group.last_alert_event_time_utc = entry.event_time_utc
        cursor.last_event_id = entry.id
        await db.commit()
        return True
