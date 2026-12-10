"""MFA enrollment reminder service.

Tracks which users have not yet enrolled in MFA and sends reminder emails
via the configured email service. Reminders are rate-limited per user.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User

logger = logging.getLogger("bastion.mfa_enrollment_reminder")

# Default: send at most one reminder per N days
_REMINDER_COOLDOWN_DAYS = 3
_REMINDER_META_KEY = "mfa_reminder"


async def needs_mfa_reminder(db: AsyncSession, user_id: str) -> bool:
    """Return True if this user has not enrolled in MFA and is due a reminder.

    Checks:
    1. MFA is not already enabled.
    2. The last reminder was sent more than *_REMINDER_COOLDOWN_DAYS* ago (or never).
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        return False

    # Check enrollment status stored in metadata
    meta: dict = user.metadata_json or {}
    if meta.get("mfa_enabled") or meta.get("totp_secret") or meta.get("mfa_method"):
        return False  # already enrolled

    # Rate-limit reminders
    reminder_info: dict = meta.get(_REMINDER_META_KEY, {})
    last_sent_str = reminder_info.get("last_sent")
    if last_sent_str:
        try:
            last_sent = datetime.fromisoformat(last_sent_str)
            if datetime.now(timezone.utc).replace(tzinfo=None) - last_sent < timedelta(days=_REMINDER_COOLDOWN_DAYS):
                return False
        except (ValueError, TypeError):
            pass

    return True


async def send_reminder(
    db: AsyncSession,
    user_id: str,
    send_fn=None,
) -> bool:
    """Send an MFA enrollment reminder to *user_id* if they are due one.

    Args:
        db: Async DB session.
        user_id: Target user.
        send_fn: Optional async callable(email, subject, body) for sending email.
                 If None, falls back to the configured email_sender service.

    Returns:
        True if a reminder was sent, False if not needed or not possible.
    """
    if not await needs_mfa_reminder(db, user_id):
        return False

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.email:
        return False

    subject = "Action required: Enable two-factor authentication"
    body = (
        f"Hi {user.display_name or user.username or 'there'},\n\n"
        "Your account does not yet have two-factor authentication (2FA) enabled.\n"
        "Enabling 2FA significantly improves your account security.\n\n"
        "Please log in and navigate to Security Settings to enroll.\n\n"
        "If you have already enrolled, you can ignore this message.\n\n"
        "— The Bastion Team"
    )

    try:
        if send_fn is not None:
            await send_fn(user.email, subject, body)
        else:
            import asyncio
            from services.email_sender import send_raw
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: send_raw(user.email, subject, body)
            )
    except Exception as exc:
        logger.warning("mfa_reminder_send_failed user_id=%s err=%s", user_id, exc)
        return False

    # Record reminder timestamp
    meta: dict = user.metadata_json or {}
    reminder_info: dict = meta.get(_REMINDER_META_KEY, {})
    reminder_info["last_sent"] = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    reminder_info["count"] = reminder_info.get("count", 0) + 1
    meta[_REMINDER_META_KEY] = reminder_info
    user.metadata_json = meta
    await db.flush()

    logger.info("mfa_reminder_sent user_id=%s count=%d", user_id, reminder_info["count"])
    return True


async def bulk_send_reminders(
    db: AsyncSession,
    limit: int = 100,
    send_fn=None,
) -> dict:
    """Send MFA enrollment reminders to all eligible users in one pass.

    Args:
        db: Async DB session.
        limit: Max users to process in one call.
        send_fn: Optional async callable(email, subject, body).

    Returns:
        Dict with keys ``sent``, ``skipped``, ``errors``.
    """
    result = await db.execute(select(User).where(User.is_active == True).limit(limit))
    users = result.scalars().all()

    sent = skipped = errors = 0
    for user in users:
        try:
            did_send = await send_reminder(db, user.id, send_fn=send_fn)
            if did_send:
                sent += 1
            else:
                skipped += 1
        except Exception as exc:
            logger.error("mfa_bulk_reminder_error user_id=%s err=%s", user.id, exc)
            errors += 1

    logger.info("mfa_bulk_reminders sent=%d skipped=%d errors=%d", sent, skipped, errors)
    return {"sent": sent, "skipped": skipped, "errors": errors}


async def get_unenrolled_users(db: AsyncSession, limit: int = 200) -> list[dict]:
    """Return a list of users who have not yet enrolled in MFA."""
    result = await db.execute(select(User).where(User.is_active == True).limit(limit))
    users = result.scalars().all()

    unenrolled = []
    for user in users:
        meta: dict = user.metadata_json or {}
        if not (meta.get("mfa_enabled") or meta.get("totp_secret") or meta.get("mfa_method")):
            unenrolled.append({
                "user_id": user.id,
                "email": user.email,
                "username": user.username,
                "created_at": user.created_at.isoformat() if user.created_at else None,
            })

    return unenrolled
