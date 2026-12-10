"""Password expiration — forced rotation after configurable days.

Tracks when each user last changed their password.  On login, if the password
is older than the configured max age, the login is blocked with a
PASSWORD_EXPIRED error and the user must reset via forgot-password flow.
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, String, DateTime, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base


class PasswordHistory(Base):
    __tablename__ = "password_history"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    changed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    # We don't store the hash here — that's in password_policy.
    # This table just tracks timestamps for expiry checking.


# Default: 90 days password max age. 0 = disabled.
_DEFAULT_MAX_AGE_DAYS = 0
_DEFAULT_WARNING_DAYS = 14

# In-memory config (could be DB-backed later)
_config = {
    "max_age_days": _DEFAULT_MAX_AGE_DAYS,
    "warning_days": _DEFAULT_WARNING_DAYS,
    "enabled": False,
}


def configure(max_age_days: int = 90, warning_days: int = 14, enabled: bool = True) -> dict:
    """Configure password expiration policy."""
    _config["max_age_days"] = max_age_days
    _config["warning_days"] = warning_days
    _config["enabled"] = enabled
    return dict(_config)


def get_config() -> dict:
    """Return current password expiration configuration."""
    return dict(_config)


async def record_password_change(db: AsyncSession, user_id: str) -> None:
    """Record that a user changed their password."""
    entry = PasswordHistory(user_id=user_id)
    db.add(entry)
    await db.flush()


async def check_password_expiry(db: AsyncSession, user_id: str) -> dict:
    """Check if a user's password has expired.

    Returns:
        {
            "expired": bool,
            "warning": bool,          # True if within warning_days of expiry
            "days_remaining": int | None,
            "last_changed": str | None,
        }
    """
    if not _config["enabled"] or _config["max_age_days"] <= 0:
        return {"expired": False, "warning": False, "days_remaining": None, "last_changed": None}

    result = await db.execute(
        select(PasswordHistory)
        .where(PasswordHistory.user_id == user_id)
        .order_by(PasswordHistory.changed_at.desc())
        .limit(1)
    )
    last = result.scalar_one_or_none()

    if not last:
        # No record — treat as very old (expired)
        return {"expired": True, "warning": True, "days_remaining": 0, "last_changed": None}

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    changed_at = last.changed_at.replace(tzinfo=timezone.utc) if last.changed_at.tzinfo is None else last.changed_at
    expiry_date = changed_at + timedelta(days=_config["max_age_days"])
    days_remaining = max(0, (expiry_date - now).days)
    expired = now >= expiry_date
    warning = not expired and days_remaining <= _config["warning_days"]

    return {
        "expired": expired,
        "warning": warning,
        "days_remaining": days_remaining,
        "last_changed": changed_at.isoformat(),
    }
