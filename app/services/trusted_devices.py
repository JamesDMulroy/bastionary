"""Trusted device management — register and verify trusted devices.

Implements the [MISSING] "Trusted device management" feature.
Users can mark devices as trusted (e.g., after MFA), allowing
subsequent logins from those devices to skip MFA.
"""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import ClassVar

from database import Base
from sqlalchemy import Boolean, Column, DateTime, String, select
from sqlalchemy.ext.asyncio import AsyncSession


class TrustedDevice(Base):
    __tablename__ = "trusted_devices"
    __table_args__: ClassVar[dict] = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    device_fingerprint = Column(String(128), nullable=False, index=True)  # hash of IP+UA+other
    device_name = Column(String(128), default="")
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(512), nullable=True)
    trusted_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)

# Trust lasts 30 days by default
DEFAULT_TRUST_DAYS = 30


def compute_device_fingerprint(user_id: str, ip: str, user_agent: str) -> str:
    """Compute a device fingerprint from available signals."""
    raw = f"{user_id}:{ip}:{user_agent}"
    return hashlib.sha256(raw.encode()).hexdigest()[:64]


async def trust_device(
    db: AsyncSession,
    user_id: str,
    ip: str,
    user_agent: str,
    device_name: str = "",
    trust_days: int = DEFAULT_TRUST_DAYS,
) -> dict:
    """Register a device as trusted for a user."""
    fingerprint = compute_device_fingerprint(user_id, ip, user_agent)

    # Check if already trusted
    result = await db.execute(
        select(TrustedDevice).where(
            TrustedDevice.user_id == user_id,
            TrustedDevice.device_fingerprint == fingerprint,
            TrustedDevice.revoked == False,
        )
    )
    existing = result.scalar_one_or_none()

    now = datetime.now(UTC).replace(tzinfo=None)
    expires = now + timedelta(days=trust_days)

    if existing:
        existing.expires_at = expires
        existing.ip_address = ip
        await db.flush()
        return {
            "id": existing.id,
            "device_fingerprint": fingerprint,
            "expires_at": expires.isoformat(),
            "renewed": True,
        }

    device = TrustedDevice(
        user_id=user_id,
        device_fingerprint=fingerprint,
        device_name=device_name,
        ip_address=ip,
        user_agent=user_agent[:512] if user_agent else "",
        expires_at=expires,
    )
    db.add(device)
    await db.flush()

    return {
        "id": device.id,
        "device_fingerprint": fingerprint,
        "expires_at": expires.isoformat(),
        "renewed": False,
    }


async def is_trusted_device(
    db: AsyncSession,
    user_id: str,
    ip: str,
    user_agent: str,
) -> bool:
    """Check if a device is trusted for a user."""
    fingerprint = compute_device_fingerprint(user_id, ip, user_agent)
    now = datetime.now(UTC).replace(tzinfo=None)

    result = await db.execute(
        select(TrustedDevice).where(
            TrustedDevice.user_id == user_id,
            TrustedDevice.device_fingerprint == fingerprint,
            TrustedDevice.revoked == False,
            TrustedDevice.expires_at > now,
        )
    )
    return result.scalar_one_or_none() is not None


async def list_trusted_devices(db: AsyncSession, user_id: str) -> list[dict]:
    """List all trusted devices for a user."""
    now = datetime.now(UTC).replace(tzinfo=None)
    result = await db.execute(
        select(TrustedDevice).where(
            TrustedDevice.user_id == user_id,
            TrustedDevice.revoked == False,
        ).order_by(TrustedDevice.trusted_at.desc())
    )
    devices = result.scalars().all()
    return [
        {
            "id": d.id,
            "device_fingerprint": d.device_fingerprint,
            "device_name": d.device_name,
            "ip_address": d.ip_address,
            "trusted_at": d.trusted_at.isoformat() if d.trusted_at else None,
            "expires_at": d.expires_at.isoformat() if d.expires_at else None,
            "is_expired": d.expires_at < now if d.expires_at else True,
        }
        for d in devices
    ]


async def revoke_device(db: AsyncSession, user_id: str, device_id: str) -> bool:
    """Revoke trust for a specific device."""
    result = await db.execute(
        select(TrustedDevice).where(
            TrustedDevice.id == device_id,
            TrustedDevice.user_id == user_id,
        )
    )
    device = result.scalar_one_or_none()
    if not device:
        return False
    device.revoked = True
    await db.flush()
    return True


async def revoke_all_devices(db: AsyncSession, user_id: str) -> int:
    """Revoke all trusted devices for a user. Returns count revoked."""
    result = await db.execute(
        select(TrustedDevice).where(
            TrustedDevice.user_id == user_id,
            TrustedDevice.revoked == False,
        )
    )
    devices = result.scalars().all()
    count = 0
    for d in devices:
        d.revoked = True
        count += 1
    await db.flush()
    return count
