"""SMS authentication service — send/verify codes, SMS login.

Uses a configurable HTTP provider (SMS_PROVIDER_URL + SMS_API_KEY).
Falls back to logging the code when SMS_PROVIDER_URL is not set (dev mode).
"""

import hashlib
import hmac
import logging
import random
import uuid
from datetime import UTC, datetime, timedelta

from database import Base
from sqlalchemy import Boolean, DateTime, String, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column
from utils.errors import AuthError, ValidationError
from utils.sql_like import LIKE_ESCAPE, escape_like

logger = logging.getLogger("bastion.sms_auth")

_CODE_TTL_MINUTES = 10


# ── ORM model ──────────────────────────────────────────────────────────────────

class SMSCode(Base):
    __tablename__ = "sms_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    phone: Mapped[str] = mapped_column(String(32), index=True)
    code_hash: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def _generate_code() -> str:
    return f"{random.SystemRandom().randint(0, 999999):06d}"


def _get_config():
    """Return (provider_url, api_key) from environment/settings."""
    from config import get_settings
    s = get_settings()
    provider_url = getattr(s, "sms_provider_url", None) or ""
    api_key = getattr(s, "sms_api_key", None) or ""
    return provider_url.strip(), api_key.strip()


async def _dispatch_sms(phone: str, message: str) -> bool:
    """Send SMS via the configured provider (multi-PSP router). Returns True on success."""
    try:
        from services.sms.router import send_sms
        result = await send_sms(to=phone, message=message)
        if not result.success:
            logger.warning("sms_dispatch_failed phone=%s provider=%s error=%s",
                           phone, result.provider, result.error)
        return result.success
    except Exception:
        logger.exception("sms_dispatch_failed phone=%s", phone)
        return False


# ── Public API ─────────────────────────────────────────────────────────────────

async def send_sms_code(db: AsyncSession, phone: str) -> dict:
    """Generate a 6-digit code, store it hashed, and send via configured provider."""
    phone = phone.strip()
    if not phone:
        raise ValidationError("Phone number is required")

    code = _generate_code()
    now = datetime.now(UTC).replace(tzinfo=None)
    expires = now + timedelta(minutes=_CODE_TTL_MINUTES)

    record = SMSCode(
        phone=phone,
        code_hash=_hash_code(code),
        expires_at=expires,
    )
    db.add(record)
    await db.flush()

    message = f"Your verification code is {code}. Expires in {_CODE_TTL_MINUTES} minutes."
    await _dispatch_sms(phone, message)

    return {"phone": phone, "sent": True, "expires_in_minutes": _CODE_TTL_MINUTES}


async def verify_sms_code(db: AsyncSession, phone: str, code: str) -> bool:
    """Verify a code for the given phone. Marks it used. Raises AuthError on failure."""
    phone = phone.strip()
    now = datetime.now(UTC).replace(tzinfo=None)

    result = await db.execute(
        select(SMSCode).where(
            SMSCode.phone == phone,
            SMSCode.used == False,
            SMSCode.expires_at > now,
        ).order_by(SMSCode.created_at.desc()).limit(1)
    )
    record = result.scalar_one_or_none()
    if not record:
        raise AuthError("No valid SMS code found. Request a new one.")

    if not hmac.compare_digest(record.code_hash, _hash_code(code)):
        raise AuthError("Invalid SMS code")

    record.used = True
    await db.flush()
    return True


async def sms_login(db: AsyncSession, phone: str, code: str) -> dict:
    """Verify code then find or create user by phone number, return JWT session."""
    await verify_sms_code(db, phone, code)

    from models.user import User

    import services.auth as auth_svc

    result = await db.execute(select(User).where(User.phone_number == phone))
    user = result.scalar_one_or_none()

    # An SMS code is one factor. It must not stand in for the password and
    # authenticator code of an enrolled account or a superadmin, or a SIM swap
    # becomes a full sign-in (covers: BS1).
    if user and (user.mfa_enabled or getattr(user, "is_superadmin", False)):
        raise AuthError("This account signs in with its password and authenticator code")

    if not user:
        # Auto-create a minimal user account for this phone number
        safe_username = f"sms_{phone.replace('+', '').replace(' ', '')[:20]}"
        # Ensure uniqueness
        from sqlalchemy import func as sqlfunc
        count = (await db.execute(
            select(sqlfunc.count(User.id)).where(User.username.like(f"{escape_like(safe_username)}%", escape=LIKE_ESCAPE))
        )).scalar() or 0
        if count:
            safe_username = f"{safe_username}_{count}"
        user = User(
            email=f"{safe_username}@sms.bastionary.internal",
            username=safe_username,
            password_hash="!sms-only",
            display_name=phone,
            phone_number=phone,
            phone_verified=True,
            phone_verified_at=datetime.now(UTC).replace(tzinfo=None),
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
    elif not user.phone_verified:
        user.phone_verified = True
        user.phone_verified_at = datetime.now(UTC).replace(tzinfo=None)
        await db.flush()

    return await auth_svc.create_login_session(db, user)
