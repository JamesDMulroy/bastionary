"""MFA service — TOTP setup, verification, validation, and disable."""

import base64
import io
import logging
import threading
import time

import pyotp
import qrcode
from models.user import User
from qrcode.image.pure import PyPNGImage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthError, ValidationError
from utils.security import create_access_token, decode_token

from services.encryption import decrypt_field, encrypt_field

ISSUER_NAME = "Bastionary"
MFA_TOKEN_EXPIRE_MINUTES = 10
logger = logging.getLogger("bastion.mfa")


def _generate_secret() -> str:
    return pyotp.random_base32()


def _verify_totp(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


# (user id, code) pairs accepted recently -> time they stop being valid.
_used_totp: dict[tuple[str, str], float] = {}
_used_totp_lock = threading.Lock()


def _claim_totp_code(user_id: str, code: str) -> None:
    now = time.time()
    with _used_totp_lock:
        for key in [k for k, until in _used_totp.items() if until < now]:
            del _used_totp[key]
        if (user_id, code) in _used_totp:
            raise AuthError("Invalid TOTP code")
        # valid_window=1 accepts the previous, current and next 30-second step.
        _used_totp[(user_id, code)] = now + 120


def _generate_qr_data_url(secret: str, email: str) -> str:
    uri = pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=ISSUER_NAME)
    # Pure-Python PNG writer: no image library to keep patched.
    img = qrcode.make(uri, image_factory=PyPNGImage)
    buf = io.BytesIO()
    img.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


async def setup_mfa(db: AsyncSession, user: User) -> dict:
    """Generate a TOTP secret and QR code for MFA setup.

    Does NOT enable MFA yet — the user must verify with a code first.
    Returns the secret (base32) and a QR data URL.
    """
    if user.mfa_enabled:
        raise ValidationError("MFA is already enabled")

    secret = _generate_secret()
    # Store the provisional secret so verify can check it
    user.mfa_secret = encrypt_field(secret)
    await db.flush()

    qr_data_url = _generate_qr_data_url(secret, user.email)
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=ISSUER_NAME)

    return {
        "secret": secret,
        "otpauth_uri": uri,
        "qr_code": qr_data_url,
    }


async def verify_mfa(db: AsyncSession, user: User, code: str) -> dict:
    """Verify a TOTP code to enable MFA.

    The user must have called setup first (mfa_secret is set but mfa_enabled is False).
    """
    if user.mfa_enabled:
        raise ValidationError("MFA is already enabled")
    if not user.mfa_secret:
        raise ValidationError("MFA setup not initiated — call /mfa/setup first")

    if not _verify_totp(decrypt_field(user.mfa_secret), code):
        raise AuthError("Invalid TOTP code")

    user.mfa_enabled = True
    await db.flush()
    await end_sessions_after_admin_enrolment(db, user)

    try:
        from services.email_service import send_mfa_enrolled_email
        await send_mfa_enrolled_email(user.email)
    except Exception:
        logger.exception("failed_to_send_mfa_enrolled_email user=%s", user.id)

    return {"mfa_enabled": True}


async def disable_mfa(db: AsyncSession, user: User, code: str) -> dict:
    """Disable MFA. Requires a valid TOTP code."""
    if not user.mfa_enabled:
        raise ValidationError("MFA is not enabled")

    if not _verify_totp(decrypt_field(user.mfa_secret), code):
        raise AuthError("Invalid TOTP code")

    user.mfa_enabled = False
    user.mfa_secret = None
    await db.flush()

    return {"mfa_enabled": False}


def create_mfa_token(user_id: str) -> str:
    """Create a short-lived JWT that proves the user passed password auth but still needs MFA."""
    return create_access_token(
        user_id,
        token_type="mfa_pending",
        expires_minutes=MFA_TOKEN_EXPIRE_MINUTES,
    )


async def validate_mfa(db: AsyncSession, mfa_token: str, code: str) -> User:
    """Validate MFA token + TOTP code. Returns the user on success."""
    payload = decode_token(mfa_token)
    if not payload or payload.get("type") != "mfa_pending":
        raise AuthError("Invalid or expired MFA token")

    user_id = payload["sub"]
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise AuthError("Account disabled or not found")
    if not user.mfa_enabled or not user.mfa_secret:
        raise AuthError("MFA is not enabled for this account")

    # Wrong codes count toward the same lockout as wrong passwords, so one
    # mfa_token cannot be used to try every six-digit code.
    from services.account_lockout import (
        check_lockout,
        clear_lockout,
        record_failed_attempt_committed,
    )
    is_locked, reason = await check_lockout(db, user.id)
    if is_locked:
        raise AuthError(reason or "Account temporarily locked")

    code = (code or "").strip()
    if not _verify_totp(decrypt_field(user.mfa_secret), code):
        await record_failed_attempt_committed(user.id)
        raise AuthError("Invalid TOTP code")

    # A code is accepted once: a code seen over someone's shoulder or captured
    # in transit cannot be used again inside its validity window.
    _claim_totp_code(str(user.id), code)
    await clear_lockout(db, user.id)

    return user


async def end_sessions_after_admin_enrolment(db: AsyncSession, user: User) -> None:
    """A superadmin who just enrolled signs in again, with the code (covers: BS1).

    Sessions opened before enrolment never passed a second factor; ending them
    stops a stolen password-only session from gaining admin power by enrolling.
    """
    if not getattr(user, "is_superadmin", False):
        return
    from services.session_service import revoke_all_sessions
    await revoke_all_sessions(db, user.id)
    logger.info("admin_mfa_enrolled_sessions_ended user_id=%s", user.id)
