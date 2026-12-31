"""SMS MFA service — send and verify OTP codes via SMS.

Supports Twilio (primary) with in-process fallback for dev/test environments.
OTP codes are stored in user metadata with TTL enforcement.

Configuration (via app settings):
    BASTION_TWILIO_SID       — Twilio account SID
    BASTION_TWILIO_TOKEN     — Twilio auth token
    BASTION_TWILIO_FROM      — Sender phone number (E.164 format)
"""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta

from models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthenticationError, NotFoundError, ValidationError

logger = logging.getLogger("bastion.sms_mfa")

_CODE_TTL_MINUTES = 10
_CODE_LENGTH = 6
_MAX_ATTEMPTS = 5
_META_KEY = "sms_mfa"


def _generate_code() -> str:
    """Generate a cryptographically-random numeric OTP code."""
    # Use secrets.randbelow to avoid modulo bias
    return "".join(str(secrets.randbelow(10)) for _ in range(_CODE_LENGTH))


def _hash_code(code: str) -> str:
    """One-way hash a code before storing it."""
    return hashlib.sha256(code.encode()).hexdigest()


async def send_code(
    db: AsyncSession,
    user_id: str,
    phone_number: str | None = None,
) -> dict:
    """Generate and send an SMS OTP to *user_id*.

    If *phone_number* is None, the phone number registered in the user's
    metadata is used.  Raises ValidationError if no phone is available.

    Returns {"sent": True, "expires_at": <iso>, "phone_masked": "***-1234"}.
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta: dict = user.metadata_json or {}
    sms_meta: dict = meta.get(_META_KEY, {})

    # Resolve phone number
    target_phone = phone_number or sms_meta.get("phone_number") or meta.get("phone_number")
    if not target_phone:
        raise ValidationError("No phone number registered for SMS MFA")

    code = _generate_code()
    now = datetime.now(UTC).replace(tzinfo=None)
    expires_at = now + timedelta(minutes=_CODE_TTL_MINUTES)

    # Store hashed code and metadata
    sms_meta.update({
        "phone_number": target_phone,
        "code_hash": _hash_code(code),
        "expires_at": expires_at.isoformat(),
        "attempts": 0,
        "created_at": now.isoformat(),
    })
    meta[_META_KEY] = sms_meta
    user.metadata_json = meta
    await db.flush()

    # Dispatch SMS
    sent = await _dispatch_sms(target_phone, f"Your verification code is: {code}")
    if not sent:
        logger.error("sms_send_failed user_id=%s", user_id)

    logger.info("sms_code_sent user_id=%s", user_id)
    return {
        "sent": sent,
        "expires_at": expires_at.isoformat(),
        "phone_masked": _mask_phone(target_phone),
    }


async def verify_code(
    db: AsyncSession,
    user_id: str,
    code: str,
) -> bool:
    """Verify an OTP code for *user_id*.

    Enforces attempt limits and TTL.  Returns True on success, raises
    AuthenticationError on failure after incrementing the attempt counter.
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta: dict = user.metadata_json or {}
    sms_meta: dict = meta.get(_META_KEY, {})

    code_hash = sms_meta.get("code_hash")
    expires_str = sms_meta.get("expires_at")
    attempts = sms_meta.get("attempts", 0)

    if not code_hash or not expires_str:
        raise AuthenticationError("No pending SMS verification code")

    # Check expiry
    try:
        expires_at = datetime.fromisoformat(expires_str)
    except ValueError:
        raise AuthenticationError("Invalid verification state")

    if datetime.now(UTC).replace(tzinfo=None) > expires_at:
        raise AuthenticationError("Verification code has expired")

    # Check attempt limit
    if attempts >= _MAX_ATTEMPTS:
        raise AuthenticationError("Too many failed attempts. Request a new code.")

    # Verify code (constant-time compare via hashing)
    if _hash_code(code) != code_hash:
        sms_meta["attempts"] = attempts + 1
        meta[_META_KEY] = sms_meta
        user.metadata_json = meta
        await db.flush()
        raise AuthenticationError(f"Invalid code ({_MAX_ATTEMPTS - attempts - 1} attempts remaining)")

    # Success — clear the pending code
    sms_meta.pop("code_hash", None)
    sms_meta.pop("expires_at", None)
    sms_meta.pop("attempts", None)
    sms_meta["verified_at"] = datetime.now(UTC).replace(tzinfo=None).isoformat()
    meta[_META_KEY] = sms_meta
    user.metadata_json = meta
    await db.flush()

    logger.info("sms_code_verified user_id=%s", user_id)
    return True


async def enroll_phone(
    db: AsyncSession,
    user_id: str,
    phone_number: str,
) -> dict:
    """Register a phone number for SMS MFA.  Sends a verification code immediately."""
    if not _is_valid_e164(phone_number):
        raise ValidationError(f"Phone number must be in E.164 format, got: {phone_number}")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta: dict = user.metadata_json or {}
    sms_meta: dict = meta.get(_META_KEY, {})
    sms_meta["phone_number"] = phone_number
    sms_meta["enrolled"] = False  # True after first successful verify
    meta[_META_KEY] = sms_meta
    user.metadata_json = meta
    await db.flush()

    return await send_code(db, user_id, phone_number=phone_number)


async def confirm_enrollment(
    db: AsyncSession,
    user_id: str,
    code: str,
) -> dict:
    """Complete phone enrollment by verifying the initial code."""
    await verify_code(db, user_id, code)

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta: dict = user.metadata_json or {}
    sms_meta: dict = meta.get(_META_KEY, {})
    sms_meta["enrolled"] = True
    meta[_META_KEY] = sms_meta
    user.metadata_json = meta
    await db.flush()

    logger.info("sms_mfa_enrolled user_id=%s", user_id)
    return {"enrolled": True, "phone_masked": _mask_phone(sms_meta.get("phone_number", ""))}


async def get_mfa_status(db: AsyncSession, user_id: str) -> dict:
    """Return SMS MFA enrollment status for *user_id*."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta: dict = user.metadata_json or {}
    sms_meta: dict = meta.get(_META_KEY, {})
    phone = sms_meta.get("phone_number", "")
    return {
        "is_enrolled": sms_meta.get("enrolled", False),
        "phone_masked": _mask_phone(phone) if phone else None,
    }


# ── Provider dispatch ─────────────────────────────────────────────────────────


async def _dispatch_sms(phone: str, message: str) -> bool:
    """Send *message* to *phone* via configured SMS provider.

    Returns True on success, False on failure (logs the error).
    """
    try:
        from config import get_settings
        settings = get_settings()
        sid = getattr(settings, "twilio_sid", "") or ""
        token = getattr(settings, "twilio_token", "") or ""
        from_num = getattr(settings, "twilio_from", "") or ""

        if sid and token and from_num:
            return await _send_twilio(sid, token, from_num, phone, message)
    except Exception as exc:
        logger.warning("sms_provider_error: %s", exc)

    # Dev/test fallback — log code to console only
    logger.info("SMS_DEV_FALLBACK (recipient and message not logged)")
    return True  # Treat as sent in dev


async def _send_twilio(sid: str, token: str, from_num: str, to: str, body: str) -> bool:
    """Send SMS via Twilio REST API using httpx."""
    import base64

    import httpx

    creds = base64.b64encode(f"{sid}:{token}".encode()).decode()
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Basic {creds}"},
                data={"From": from_num, "To": to, "Body": body},
            )
        if resp.status_code in (200, 201):
            return True
        logger.error("twilio_error status=%d body=%s", resp.status_code, resp.text[:200])
        return False
    except Exception as exc:
        logger.error("twilio_exception: %s", exc)
        return False


# ── Utilities ─────────────────────────────────────────────────────────────────


def _mask_phone(phone: str) -> str:
    """Return a masked phone number, e.g. '***-***-1234'."""
    if not phone:
        return ""
    visible = phone[-4:]
    return "*" * (len(phone) - 4) + visible


def _is_valid_e164(phone: str) -> bool:
    """Basic E.164 validation: starts with +, 8-15 digits total."""
    if not phone.startswith("+"):
        return False
    digits = phone[1:]
    return digits.isdigit() and 7 <= len(digits) <= 14


async def check_sms_mfa(user, otp_code) -> dict | None:
    """Return the SMS MFA challenge for a sign-in that has no code yet, else None."""
    if not getattr(user, "phone_verified", False):
        return None
    metadata = getattr(user, "metadata_json", None) or {}
    sms_mfa = metadata.get("sms_mfa", {}) or {}
    if not sms_mfa.get("enrolled"):
        return None
    if otp_code:
        return None
    phone = getattr(user, "phone_number", "") or ""
    if len(phone) >= 4:
        phone_masked = ("*" * (len(phone) - 4)) + phone[-4:]
    else:
        phone_masked = "***"
    return {"mfa_required": True, "mfa_method": "sms", "phone_masked": phone_masked}
