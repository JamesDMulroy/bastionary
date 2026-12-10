"""Username change cooldown — rate limiting on username changes.

Prevents rapid username cycling (e.g., squatting, impersonation).
Default cooldown: 30 days between username changes.
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, String, DateTime, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base


class UsernameChangeLog(Base):
    __tablename__ = "username_change_log"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    old_username = Column(String(64), nullable=False)
    new_username = Column(String(64), nullable=False)
    changed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


# Default cooldown: 30 days
_COOLDOWN_DAYS = 30


def set_cooldown_days(days: int) -> None:
    global _COOLDOWN_DAYS
    _COOLDOWN_DAYS = days


def get_cooldown_days() -> int:
    return _COOLDOWN_DAYS


async def check_cooldown(db: AsyncSession, user_id: str) -> dict:
    """Check if the user can change their username.

    Returns {"allowed": bool, "next_allowed_at": str | None, "days_remaining": int}.
    """
    result = await db.execute(
        select(UsernameChangeLog)
        .where(UsernameChangeLog.user_id == user_id)
        .order_by(UsernameChangeLog.changed_at.desc())
        .limit(1)
    )
    last = result.scalar_one_or_none()

    if not last:
        return {"allowed": True, "next_allowed_at": None, "days_remaining": 0}

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    changed_at = last.changed_at
    if changed_at.tzinfo is None:
        changed_at = changed_at.replace(tzinfo=timezone.utc)
    next_allowed = changed_at + timedelta(days=_COOLDOWN_DAYS)
    if now >= next_allowed:
        return {"allowed": True, "next_allowed_at": None, "days_remaining": 0}

    days_remaining = max(0, (next_allowed - now).days)
    return {
        "allowed": False,
        "next_allowed_at": next_allowed.isoformat(),
        "days_remaining": days_remaining,
    }


async def record_change(db: AsyncSession, user_id: str,
                        old_username: str, new_username: str) -> None:
    """Record a username change."""
    entry = UsernameChangeLog(
        user_id=user_id,
        old_username=old_username,
        new_username=new_username,
    )
    db.add(entry)
    await db.flush()


async def get_history(db: AsyncSession, user_id: str, limit: int = 10) -> list[dict]:
    """Get username change history for a user."""
    result = await db.execute(
        select(UsernameChangeLog)
        .where(UsernameChangeLog.user_id == user_id)
        .order_by(UsernameChangeLog.changed_at.desc())
        .limit(limit)
    )
    rows = result.scalars().all()
    return [
        {
            "id": r.id,
            "old_username": r.old_username,
            "new_username": r.new_username,
            "changed_at": r.changed_at.isoformat() if r.changed_at else None,
        }
        for r in rows
    ]
