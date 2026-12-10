"""Account recovery service — email-based password reset flow.

Uses the same JWT reset-token infrastructure as services/auth.py but exposes
async methods suited for use in the account_recovery router.
"""

import logging
import secrets
import threading
import time

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.user import User
from utils.errors import AuthError, ValidationError
from utils.security import (
    create_access_token,
    decode_token,
    hash_password,
)

logger = logging.getLogger("bastion.account_recovery")

RECOVERY_CODE_EXPIRE_MINUTES = 30

# Single-use enforcement: track jti -> expiry so reset tokens cannot be replayed.
_used_reset_jti: dict[str, float] = {}
_used_reset_lock = threading.Lock()


def _prune(now: float) -> None:
    expired = [j for j, exp in _used_reset_jti.items() if exp < now]
    for j in expired:
        _used_reset_jti.pop(j, None)


def _password_fingerprint(user: User) -> str:
    """Short digest of the current password hash. A reset token carries it, so
    the token stops working in every worker the moment the password changes."""
    import hashlib
    return hashlib.sha256((user.password_hash or "").encode()).hexdigest()[:16]


async def request_recovery(db: AsyncSession, email: str) -> dict:
    """Begin the recovery flow for *email*.

    Always returns the same payload regardless of whether the account exists to
    avoid leaking which addresses are registered.

    Returns a dict with ``sent=True`` and, in debug mode only, the
    ``reset_token`` (so tests can complete the flow without a real SMTP server).
    """
    from config import get_settings

    email = email.strip().lower()
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        return {"sent": True}

    jti = secrets.token_urlsafe(16)
    token = create_access_token(
        user.id,
        extra={"jti": jti, "ph": _password_fingerprint(user)},
        token_type="reset",
        expires_minutes=RECOVERY_CODE_EXPIRE_MINUTES,
    )

    # Attempt email delivery (best-effort — never block the response on failure).
    try:
        from services.email_service import send_password_reset_email
        reset_url = f"{get_settings().app_url}/reset-password?token={token}"
        await send_password_reset_email(user.email, reset_url)
    except Exception:
        logger.exception("account_recovery_email_failed user_id=%s", user.id)

    response: dict = {"sent": True}
    if get_settings().debug:
        response["reset_token"] = token
    return response


async def verify_code(db: AsyncSession, user_id: str, code: str) -> dict:
    """Verify a recovery token for *user_id*.

    *code* is expected to be the signed JWT reset token.  Returns
    ``{"verified": True}`` on success, raises ``AuthError`` on failure.
    """
    payload = decode_token(code)
    if not payload or payload.get("type") != "reset":
        raise AuthError("Invalid or expired recovery token")

    if payload.get("sub") != user_id:
        raise AuthError("Recovery token does not match the authenticated user")

    jti = payload.get("jti")
    if not jti:
        raise AuthError("Recovery token missing jti — refuse legacy tokens")

    now = time.time()
    with _used_reset_lock:
        _prune(now)
        if jti in _used_reset_jti:
            raise AuthError("Recovery token already used")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not payload.get("ph") or not secrets.compare_digest(
        str(payload["ph"]), _password_fingerprint(user)
    ):
        raise AuthError("Invalid or expired recovery token")

    return {"verified": True, "jti": jti, "exp": float(payload.get("exp") or now + 3600)}


async def reset_password(db: AsyncSession, user_id: str, new_password: str, code: str) -> dict:
    """Reset the password for *user_id*. *code* is the emailed reset token: it
    is verified here and used up, so a login session alone can never set a new
    password, and the same token cannot be used twice.

    Raises ``ValidationError`` for weak passwords, ``AuthError`` if the user is
    not found or is deactivated.
    """
    if len(new_password) < 8:
        raise ValidationError("Password must be at least 8 characters")

    checked = await verify_code(db, user_id, code)
    with _used_reset_lock:
        if checked["jti"] in _used_reset_jti:
            raise AuthError("Recovery token already used")
        _used_reset_jti[checked["jti"]] = checked["exp"]

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise AuthError("User not found")
    if not user.is_active:
        raise AuthError("Account is deactivated")

    user.password_hash = hash_password(new_password)

    # A password reset ends every existing session, as a password change does.
    from sqlalchemy import update as sql_update
    from models.user import Session
    await db.execute(
        sql_update(Session)
        .where(Session.user_id == user_id, Session.revoked == False)  # noqa: E712
        .values(revoked=True)
    )
    await db.flush()

    logger.info("account_recovery_password_reset user_id=%s", user_id)
    return {"reset": True, "user_id": user_id}
