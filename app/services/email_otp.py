"""Email OTP service — DB-backed 6-digit one-time codes for passwordless login/MFA.

Backed by the email_otp_codes table so codes survive restarts and are shared across
gunicorn workers. All verify/login failures return one uniform message to avoid
enumeration oracles."""

import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from models.email_otp import EmailOTPCode
from config import get_settings
from utils.errors import AuthError
from utils.security import create_access_token, create_refresh_token, hash_token

MAX_ATTEMPTS = 5
_ISSUANCE_CAP = 3
_ISSUANCE_WINDOW_MINUTES = 15
_GENERIC_ERROR = "Invalid or expired code"


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def create_otp(db: AsyncSession, email: str, ip: str | None = None) -> str:
    """Create + persist a one-time code for ``email``; return the plaintext code.

    Enforces an issuance cap (max ``_ISSUANCE_CAP`` unused, non-expired codes per
    email within ``_ISSUANCE_WINDOW_MINUTES``) so a flood of resends cannot reset
    the per-code attempt budget. Raises the uniform AuthError when the cap is hit.
    """
    email_lower = email.lower()
    now = _now()
    window_start = now - timedelta(minutes=_ISSUANCE_WINDOW_MINUTES)
    count_stmt = select(func.count()).select_from(EmailOTPCode).where(
        EmailOTPCode.email == email_lower,
        EmailOTPCode.used_at.is_(None),
        EmailOTPCode.expires_at > now,
        EmailOTPCode.created_at > window_start,
    )
    existing = (await db.execute(count_stmt)).scalar() or 0
    if existing >= _ISSUANCE_CAP:
        raise AuthError(_GENERIC_ERROR)
    code = f"{secrets.randbelow(1000000):06d}"
    user = (await db.execute(select(User).where(User.email == email_lower))).scalar_one_or_none()
    user_id = user.id if user else None
    expiry = get_settings().email_otp_expiry_minutes
    row = EmailOTPCode(
        email=email_lower,
        code_hash=hash_token(code),
        expires_at=now + timedelta(minutes=expiry),
        attempts=0,
        ip_address=ip,
        user_id=user_id,
    )
    db.add(row)
    await db.flush()
    return code


async def _record_failed_attempt_committed(row_id) -> None:
    """Atomically bump one code's attempt counter and commit it out of band
    (same pattern as account_lockout.record_failed_attempt_committed)."""
    from sqlalchemy import update as sql_update
    import database

    async with database.async_session() as side:
        await side.execute(
            sql_update(EmailOTPCode)
            .where(EmailOTPCode.id == row_id)
            .values(attempts=EmailOTPCode.attempts + 1)
        )
        await side.commit()


async def verify_otp(db: AsyncSession, email: str, code: str) -> bool:
    """Verify ``code`` against the most-recent unused code for ``email``.

    Single-use: a correct code is marked consumed. Wrong codes increment a durable
    per-row attempt counter and lock the code after ``MAX_ATTEMPTS``. Every failure
    raises the same uniform AuthError.
    """
    email_lower = email.lower()
    now = _now()
    stmt = select(EmailOTPCode).where(
        EmailOTPCode.email == email_lower,
        EmailOTPCode.used_at.is_(None),
    ).order_by(EmailOTPCode.created_at.desc())
    row = (await db.execute(stmt)).scalars().first()
    if row is None:
        raise AuthError(_GENERIC_ERROR)
    if row.expires_at <= now:
        raise AuthError(_GENERIC_ERROR)
    if row.attempts >= MAX_ATTEMPTS:
        raise AuthError(_GENERIC_ERROR)
    if not secrets.compare_digest(hash_token(code), row.code_hash):
        # Count the miss on an independent committed session: /execute rolls the
        # request session back on AuthError, which discarded a request-session
        # increment and left the code open to unlimited guessing.
        await _record_failed_attempt_committed(row.id)
        raise AuthError(_GENERIC_ERROR)
    row.used_at = now
    await db.flush()
    return True


async def otp_login(db: AsyncSession, email: str, code: str) -> dict:
    """Passwordless login via email OTP. Returns JWT tokens on success.

    An unknown/inactive account raises the SAME uniform error as a bad code, so
    the endpoint is not an account-existence oracle.
    """
    await verify_otp(db, email, code)
    user = (await db.execute(select(User).where(User.email == email.lower()))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise AuthError(_GENERIC_ERROR)
    # Same policy as a password login: SSO-required organisations, lockout,
    # hooks, risk, flows and MFA all apply, and the tokens are session-bound.
    from services.auth import passwordless_login
    result = await passwordless_login(db, user, "email_otp")
    if "access_token" not in result:
        return result  # MFA challenge
    return {
        "access_token": result["access_token"],
        "refresh_token": result["refresh_token"],
        "token_type": "bearer",
        "user_id": user.id,
    }


async def get_pending_count(db: AsyncSession) -> int:
    """Count unused, non-expired codes (monitoring)."""
    now = _now()
    stmt = select(func.count()).select_from(EmailOTPCode).where(
        EmailOTPCode.used_at.is_(None),
        EmailOTPCode.expires_at > now,
    )
    return (await db.execute(stmt)).scalar() or 0
