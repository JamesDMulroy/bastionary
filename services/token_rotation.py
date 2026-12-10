"""Refresh token rotation with reuse detection.

Implements the [MISSING] "Refresh token rotation + reuse detection" feature.

Each refresh token belongs to a "family" (the original login session).
When a refresh token is used, a new one is issued and the old one is marked used.
If a previously-used token is presented again, the entire family is revoked
(indicates token theft).
"""

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Boolean, Integer, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base
from utils.security import hash_token

logger = logging.getLogger("bastion.token_rotation")


class RefreshTokenRecord(Base):
    """Tracks refresh token families for rotation and reuse detection."""
    __tablename__ = "refresh_token_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String(36), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    used = Column(Boolean, default=False)
    revoked = Column(Boolean, default=False)
    generation = Column(Integer, default=0)  # How many rotations from the original
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    used_at = Column(DateTime, nullable=True)


async def create_token_family(db: AsyncSession, user_id: str,
                                refresh_token: str) -> str:
    """Register a new refresh token family (called on login).

    Returns the family_id for tracking.
    """
    family_id = str(uuid.uuid4())
    record = RefreshTokenRecord(
        family_id=family_id,
        token_hash=hash_token(refresh_token),
        user_id=user_id,
        generation=0,
    )
    db.add(record)
    await db.flush()
    return family_id


async def rotate_token(db: AsyncSession, old_refresh_token: str,
                        new_refresh_token: str) -> dict:
    """Rotate a refresh token. Returns rotation result.

    If the old token was already used, this is a reuse attack — revoke the
    entire family and raise an error.
    """
    old_hash = hash_token(old_refresh_token)

    result = await db.execute(
        select(RefreshTokenRecord).where(
            RefreshTokenRecord.token_hash == old_hash,
        )
    )
    old_record = result.scalar_one_or_none()

    if not old_record:
        # Token not in our tracking system — could be from before rotation was enabled
        return {"rotated": False, "reason": "token_not_tracked"}

    if old_record.revoked:
        return {"rotated": False, "reason": "family_revoked"}

    if old_record.used:
        # REUSE DETECTED — revoke entire family
        logger.warning(
            "refresh_token_reuse_detected family=%s user=%s generation=%d",
            old_record.family_id, old_record.user_id, old_record.generation,
        )
        await _revoke_family(db, old_record.family_id)
        return {
            "rotated": False,
            "reason": "reuse_detected",
            "family_revoked": True,
        }

    # Mark old token as used
    old_record.used = True
    old_record.used_at = datetime.now(timezone.utc).replace(tzinfo=None)

    # Create new token record in same family
    new_record = RefreshTokenRecord(
        family_id=old_record.family_id,
        token_hash=hash_token(new_refresh_token),
        user_id=old_record.user_id,
        generation=old_record.generation + 1,
    )
    db.add(new_record)
    await db.flush()

    return {
        "rotated": True,
        "family_id": old_record.family_id,
        "generation": new_record.generation,
    }


async def revoke_family_by_token(db: AsyncSession, refresh_token: str) -> bool:
    """Revoke an entire token family given any token in the family."""
    token_hash = hash_token(refresh_token)
    result = await db.execute(
        select(RefreshTokenRecord).where(
            RefreshTokenRecord.token_hash == token_hash,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        return False
    await _revoke_family(db, record.family_id)
    return True


async def _revoke_family(db: AsyncSession, family_id: str) -> int:
    """Revoke all tokens in a family. Returns count revoked."""
    result = await db.execute(
        select(RefreshTokenRecord).where(
            RefreshTokenRecord.family_id == family_id,
            RefreshTokenRecord.revoked == False,
        )
    )
    records = result.scalars().all()
    count = 0
    for r in records:
        r.revoked = True
        count += 1
    await db.flush()
    logger.info("revoked_token_family family=%s count=%d", family_id, count)
    return count


async def cleanup_old_records(db: AsyncSession, max_generation: int = 100) -> int:
    """Clean up old token records that are fully rotated past."""
    result = await db.execute(
        select(RefreshTokenRecord).where(
            RefreshTokenRecord.used == True,
            RefreshTokenRecord.generation < max_generation - 10,
        )
    )
    old = result.scalars().all()
    count = len(old)
    for r in old:
        await db.delete(r)
    await db.flush()
    return count
