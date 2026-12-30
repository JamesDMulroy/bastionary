"""MFA service — device management, recovery codes, TOTP verification."""

import secrets

import pyotp
from models.mfa import MFADevice, MFADeviceType, MFARecoveryCode
from models.user import User
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthError, ValidationError
from utils.security import hash_token

from services.encryption import decrypt_field, encrypt_field
from services.mfa import (
    ISSUER_NAME,
    _generate_qr_data_url,
    _generate_secret,
    _verify_totp,
    end_sessions_after_admin_enrolment,
)

RECOVERY_CODE_COUNT = 10


def generate_totp_secret() -> str:
    """Generate a new TOTP secret (base32)."""
    return _generate_secret()


def verify_totp(secret: str, code: str) -> bool:
    """Validate a 6-digit TOTP code against a secret."""
    return _verify_totp(secret, code)


def generate_recovery_codes(count: int = RECOVERY_CODE_COUNT) -> list[str]:
    """Generate a list of single-use recovery codes."""
    return [secrets.token_hex(4).upper() for _ in range(count)]


async def setup_device(db: AsyncSession, user: User) -> dict:
    """Create a new TOTP device for the user. Returns QR URI and secret.

    Does NOT mark the device as verified — caller must verify with a code first.
    Also generates recovery codes if this is the user's first device.
    """
    # Check if user already has a verified TOTP device
    result = await db.execute(
        select(MFADevice).where(
            MFADevice.user_id == user.id,
            MFADevice.type == MFADeviceType.totp,
            MFADevice.verified == True,
        )
    )
    if result.scalar_one_or_none():
        raise ValidationError("MFA is already enabled — disable first to re-setup")

    # Remove any unverified devices (abandoned setup)
    await db.execute(
        delete(MFADevice).where(
            MFADevice.user_id == user.id,
            MFADevice.verified == False,
        )
    )

    secret = generate_totp_secret()
    device = MFADevice(
        user_id=user.id,
        type=MFADeviceType.totp,
        secret=encrypt_field(secret),
        verified=False,
    )
    db.add(device)

    # Also store on User model for backward compat with existing login flow
    user.mfa_secret = encrypt_field(secret)
    await db.flush()

    qr_data_url = _generate_qr_data_url(secret, user.email)
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=ISSUER_NAME)

    return {
        "device_id": device.id,
        "secret": secret,
        "otpauth_uri": uri,
        "qr_code": qr_data_url,
    }


async def verify_device(db: AsyncSession, user: User, code: str) -> dict:
    """Verify a TOTP code to activate the device and enable MFA.

    Also generates recovery codes on first successful verification.
    """
    result = await db.execute(
        select(MFADevice).where(
            MFADevice.user_id == user.id,
            MFADevice.type == MFADeviceType.totp,
            MFADevice.verified == False,
        )
    )
    device = result.scalar_one_or_none()
    if not device:
        raise ValidationError("No pending MFA device — call /mfa/setup first")

    if not verify_totp(decrypt_field(device.secret), code):
        raise AuthError("Invalid TOTP code")

    device.verified = True
    user.mfa_enabled = True
    user.mfa_secret = device.secret

    # Generate recovery codes
    codes = generate_recovery_codes()
    # Clear any old recovery codes
    await db.execute(
        delete(MFARecoveryCode).where(MFARecoveryCode.user_id == user.id)
    )
    for c in codes:
        db.add(MFARecoveryCode(user_id=user.id, code_hash=hash_token(c.strip().upper())))

    await db.flush()
    await end_sessions_after_admin_enrolment(db, user)

    return {
        "mfa_enabled": True,
        "device_id": device.id,
        "recovery_codes": codes,
    }


async def challenge_totp(db: AsyncSession, user: User, code: str) -> dict:
    """Verify a TOTP code during login (the MFA challenge step)."""
    if not user.mfa_enabled:
        raise ValidationError("MFA is not enabled")

    # Find verified TOTP device
    result = await db.execute(
        select(MFADevice).where(
            MFADevice.user_id == user.id,
            MFADevice.type == MFADeviceType.totp,
            MFADevice.verified == True,
        )
    )
    device = result.scalar_one_or_none()

    # Fall back to user.mfa_secret for backward compat
    secret = decrypt_field(device.secret) if device else decrypt_field(user.mfa_secret)
    if not secret:
        raise AuthError("No MFA secret configured")

    if not verify_totp(secret, code):
        raise AuthError("Invalid TOTP code")

    return {"verified": True}


async def get_recovery_codes(db: AsyncSession, user: User) -> list[dict]:
    """Return all recovery codes for the user (showing used status)."""
    if not user.mfa_enabled:
        raise ValidationError("MFA is not enabled")

    result = await db.execute(
        select(MFARecoveryCode)
        .where(MFARecoveryCode.user_id == user.id)
        .order_by(MFARecoveryCode.created_at)
    )
    codes = result.scalars().all()
    return [{"used": c.used} for c in codes]


async def regenerate_recovery_codes(db: AsyncSession, user: User) -> list[str]:
    """Generate a fresh set of recovery codes, replacing old ones."""
    if not user.mfa_enabled:
        raise ValidationError("MFA is not enabled")

    await db.execute(
        delete(MFARecoveryCode).where(MFARecoveryCode.user_id == user.id)
    )
    codes = generate_recovery_codes()
    for c in codes:
        db.add(MFARecoveryCode(user_id=user.id, code_hash=hash_token(c.strip().upper())))
    await db.flush()
    return codes


async def verify_recovery_code(db: AsyncSession, user_id: str, code: str) -> bool:
    """Validate and consume a recovery code. Returns True on success.

    Uses an atomic UPDATE ... WHERE used=False so two concurrent requests
    cannot double-spend a single code (the second sees rowcount 0).
    """
    result = await db.execute(
        update(MFARecoveryCode)
        .where(
            MFARecoveryCode.user_id == user_id,
            MFARecoveryCode.code_hash == hash_token(code.strip().upper()),
            MFARecoveryCode.used == False,
        )
        .values(used=True)
    )
    if result.rowcount == 0:
        raise AuthError("Invalid or already used recovery code")
    await db.flush()
    return True


async def disable_device(db: AsyncSession, user: User, code: str) -> dict:
    """Disable MFA — requires a valid TOTP code. Removes devices and recovery codes."""
    if not user.mfa_enabled:
        raise ValidationError("MFA is not enabled")

    # Verify with current TOTP
    result = await db.execute(
        select(MFADevice).where(
            MFADevice.user_id == user.id,
            MFADevice.type == MFADeviceType.totp,
            MFADevice.verified == True,
        )
    )
    device = result.scalar_one_or_none()
    secret = decrypt_field(device.secret) if device else decrypt_field(user.mfa_secret)
    if not secret:
        raise AuthError("No MFA secret configured")

    if not verify_totp(secret, code):
        raise AuthError("Invalid TOTP code")

    # Remove all devices and recovery codes
    await db.execute(delete(MFADevice).where(MFADevice.user_id == user.id))
    await db.execute(delete(MFARecoveryCode).where(MFARecoveryCode.user_id == user.id))

    user.mfa_enabled = False
    user.mfa_secret = None
    await db.flush()

    return {"mfa_enabled": False}
