"""Transactional producer and crash-recoverable mail delivery core."""
# covers: BAS-035
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import random
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from models.mail_delivery import MailDeliveryAttempt, MailDeliveryJob

logger = logging.getLogger(__name__)
_REASON = re.compile(r"^[a-z][a-z0-9_]*$")


def utc_now() -> datetime:
    # covers: BAS-035
    """Return the current timezone-aware UTC instant."""
    return datetime.now(timezone.utc)


def utc_text(value: datetime) -> str:
    # covers: BAS-035
    """Serialize an aware instant as canonical UTC ISO-8601 microseconds."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("datetime_must_be_aware")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _safe_reason(value: str) -> str:
    # covers: BAS-035
    if not isinstance(value, str) or not _REASON.fullmatch(value):
        return "invalid_provider_result"
    return value


@dataclass(frozen=True)
class PreparedDelivery:
    """In-memory provider request; payload must never be persisted by this core."""
    payload: dict[str, Any]
    supports_idempotency: bool
    idempotency_window_seconds: float | None
    request_timeout_seconds: float

    def fingerprint(self, provider: str) -> str:
        # covers: BAS-035
        """Hash provider identity and the complete canonical provider payload."""
        encoded = json.dumps({"provider": provider, "payload": self.payload}, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class DeliveryOutcome:
    """Sanitized outcome returned by a sender callback."""
    accepted: bool
    reason_code: str
    message_id: str | None = None
    retryable: bool = False
    uncertain: bool = False
    retry_after_seconds: float | None = None


async def enqueue_welcome(db: AsyncSession, user_id: str, provider: str, *, now: Callable[[], datetime] = utc_now) -> MailDeliveryJob:
    # covers: BAS-035
    """Enqueue welcome mail in the caller's transaction, without committing it."""
    instant = utc_text(now())
    key = f"welcome/{user_id}"
    values = dict(id=str(uuid.uuid4()), kind="welcome", user_id=user_id, provider=provider,
                  idempotency_key=key, created_at_utc=instant, next_attempt_at_utc=instant,
                  status="pending", reason_code=None, provider_message_id=None)
    dialect = db.bind.dialect.name if db.bind is not None else ""
    if dialect == "postgresql":
        stmt = pg_insert(MailDeliveryJob).values(**values).on_conflict_do_nothing(index_elements=["idempotency_key"]).returning(MailDeliveryJob.id)
    elif dialect == "sqlite":
        stmt = sqlite_insert(MailDeliveryJob).values(**values).on_conflict_do_nothing(index_elements=["idempotency_key"]).returning(MailDeliveryJob.id)
    else:
        raise RuntimeError("mail_queue_requires_postgresql_or_sqlite")
    created_id = (await db.execute(stmt)).scalar_one_or_none()
    query = select(MailDeliveryJob).where(MailDeliveryJob.idempotency_key == key)
    if created_id is None:
        query = query.with_for_update()
    return (await db.execute(query)).scalar_one()


def _attempt_row(job: MailDeliveryJob, prepared: PreparedDelivery, started: datetime) -> MailDeliveryAttempt:
    # covers: BAS-035
    return MailDeliveryAttempt(id=str(uuid.uuid4()), job_id=job.id, started_at_utc=utc_text(started),
        provider=job.provider, idempotency_key=job.idempotency_key,
        payload_sha256=prepared.fingerprint(job.provider), outcome="prepared", reason_code=None,
        provider_message_id=None)


def _log_security_receipt(job: MailDeliveryJob, message_id: str | None) -> None:
    # covers: BAS-037
    """Emit a provider-acceptance receipt without relying on handler extras."""
    if job.kind not in ("security_privileged_signin", "security_repeated_denial"):
        return
    logger.info(json.dumps({
        "timestamp": utc_text(utc_now()), "event_kind": "security.alert.delivery",
        "job_id": job.id, "kind": job.kind, "provider": job.provider,
        "provider_message_id": message_id, "result": "accepted",
    }, separators=(",", ":"), sort_keys=True))


async def process_one(session_factory: Any, prepare: Callable[[MailDeliveryJob, Any], Awaitable[PreparedDelivery]],
                      send: Callable[[PreparedDelivery, str], Awaitable[DeliveryOutcome]], *,
                      attempt_factory: Any = None, now: Callable[[], datetime] = utc_now,
                      retry_base_seconds: float = 1.0,
                      jitter: Callable[[float], float] = lambda value: random.uniform(0.0, value)) -> bool:
    # covers: BAS-035
    """Process one due job using PostgreSQL row locks and an independent attempt ledger."""
    primary_factory = session_factory
    ledger_factory = attempt_factory or session_factory
    async with primary_factory() as db:
        if db.bind.dialect.name != "postgresql":
            raise RuntimeError("mail_consumer_requires_postgresql")
        instant = utc_text(now())
        job = (await db.execute(select(MailDeliveryJob).where(
            MailDeliveryJob.status.in_(("pending", "retry")), MailDeliveryJob.next_attempt_at_utc <= instant
        ).order_by(MailDeliveryJob.created_at_utc, MailDeliveryJob.id).with_for_update(skip_locked=True).limit(1))).scalars().first()
        if job is None:
            await db.rollback()
            return False
        attempts = (await db.execute(select(MailDeliveryAttempt).where(MailDeliveryAttempt.job_id == job.id)
                                     .order_by(MailDeliveryAttempt.started_at_utc, MailDeliveryAttempt.id))).scalars().all()
        accepted = next((item for item in reversed(attempts) if item.outcome == "accepted"), None)
        if accepted is not None:
            job.status, job.provider_message_id, job.reason_code = "accepted", accepted.provider_message_id, None
            await db.commit()
            _log_security_receipt(job, accepted.provider_message_id)
            return True
        user = None
        if job.kind == "welcome":
            from models.user import User
            user = (await db.execute(select(User).where(User.id == job.user_id).with_for_update().execution_options(populate_existing=True))).scalars().first()
            if user is None or not bool(getattr(user, "is_active", True)):
                job.status, job.reason_code = "cancelled", "user_inactive"
                await db.commit()
                return True
        try:
            prepared = await prepare(job, user)
            if not isinstance(prepared, PreparedDelivery):
                raise ValueError("invalid_prepared_delivery")
            fingerprint = prepared.fingerprint(job.provider)
            if prepared.supports_idempotency != (prepared.idempotency_window_seconds is not None):
                raise ValueError("invalid_idempotency_settings")
            if (not math.isfinite(prepared.request_timeout_seconds) or prepared.request_timeout_seconds <= 0
                    or (prepared.idempotency_window_seconds is not None
                        and (not math.isfinite(prepared.idempotency_window_seconds) or prepared.idempotency_window_seconds <= 0))):
                raise ValueError("invalid_timing_settings")
        except Exception:
            job.status, job.reason_code = "needs_review", "prepare_failed"
            await db.commit()
            logger.warning("mail delivery preparation failed", extra={"job_id": job.id, "provider": job.provider, "result": "needs_review"})
            return True
        if any(a.provider != job.provider or a.payload_sha256 != fingerprint or a.idempotency_key != job.idempotency_key for a in attempts):
            job.status, job.reason_code = "needs_review", "payload_changed"
            await db.commit()
            return True
        if attempts and not prepared.supports_idempotency and attempts[-1].outcome not in ("rejected_retryable", "rejected_permanent"):
            job.status, job.reason_code = "needs_review", "non_idempotent_uncertain"
            await db.commit()
            return True
        if attempts and attempts[-1].outcome == "rejected_permanent":
            job.status, job.reason_code = "needs_review", attempts[-1].reason_code or "permanent_rejection"
            await db.commit()
            return True
        if attempts and prepared.supports_idempotency:
            first_at = datetime.fromisoformat(attempts[0].started_at_utc.replace("Z", "+00:00"))
            window_end = first_at.timestamp() + float(prepared.idempotency_window_seconds or 0)
            if now().timestamp() + prepared.request_timeout_seconds >= window_end:
                job.status, job.reason_code = "needs_review", "idempotency_window_expiring"
                await db.commit()
                return True
        # The independent transaction makes the intent durable before provider I/O.
        attempt = _attempt_row(job, prepared, now())
        attempt_id = attempt.id
        async with ledger_factory() as ledger:
            ledger.add(attempt)
            await ledger.commit()
        try:
            outcome = await send(prepared, job.idempotency_key)
            if not isinstance(outcome, DeliveryOutcome):
                outcome = DeliveryOutcome(False, "invalid_provider_result", uncertain=True)
        except asyncio.CancelledError:
            await db.rollback()
            raise
        except Exception:
            outcome = DeliveryOutcome(False, "provider_exception", uncertain=True)
        reason = _safe_reason(outcome.reason_code)
        if outcome.accepted:
            result, status, next_at = "accepted", "accepted", None
        else:
            result, status, next_at = "rejected_permanent", "needs_review", None
            if outcome.uncertain:
                result = "uncertain"
                status = "retry" if prepared.supports_idempotency else "needs_review"
            elif outcome.retryable:
                result, status = "rejected_retryable", "retry"
            if status == "retry":
                try:
                    delay = outcome.retry_after_seconds if outcome.retry_after_seconds is not None else retry_base_seconds + max(0.0, jitter(retry_base_seconds))
                    if not isinstance(delay, (int, float)) or not math.isfinite(delay) or delay <= 0:
                        raise ValueError("invalid_retry_delay")
                    next_at = utc_text(datetime.fromtimestamp(now().timestamp() + delay, timezone.utc))
                except (ValueError, OverflowError, OSError, TypeError):
                    status, reason = "needs_review", "invalid_retry_delay"
        async with ledger_factory() as ledger:
            stored = await ledger.get(MailDeliveryAttempt, attempt_id)
            stored.outcome, stored.reason_code = result, reason
            stored.provider_message_id = outcome.message_id if outcome.accepted else None
            await ledger.commit()
        job.status, job.reason_code = status, (None if status == "accepted" else reason)
        if status == "accepted":
            job.provider_message_id = outcome.message_id
        if next_at is not None:
            job.next_attempt_at_utc = next_at
        await db.commit()
        if outcome.accepted:
            _log_security_receipt(job, outcome.message_id)
        logger.info("mail delivery completed", extra={"job_id": job.id, "provider": job.provider, "result": result})
        return True
