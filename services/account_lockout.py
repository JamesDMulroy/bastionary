"""Account lockout service — track failed login attempts and lock accounts."""

from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from models.user import User


# Config
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15
RESET_AFTER_MINUTES = 30


async def record_failed_attempt(db: AsyncSession, user_id: str) -> dict:
    """Record a failed login attempt. Returns lockout status."""
    result = await db.execute(select(User).where(User.id == user_id).with_for_update())
    user = result.scalar_one_or_none()
    if not user:
        return {"locked": False}

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # Reset counter if last failure was long ago
    if user.failed_login_at:
        last = user.failed_login_at.replace(tzinfo=None)
        if (now - last) > timedelta(minutes=RESET_AFTER_MINUTES):
            user.failed_login_count = 0

    user.failed_login_count = (user.failed_login_count or 0) + 1
    user.failed_login_at = now

    if user.failed_login_count >= MAX_FAILED_ATTEMPTS:
        user.locked_until = now + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
        await db.flush()
        return {
            "locked": True,
            "locked_until": user.locked_until.isoformat(),
            "attempts": user.failed_login_count,
        }

    await db.flush()
    return {
        "locked": False,
        "attempts": user.failed_login_count,
        "remaining": MAX_FAILED_ATTEMPTS - user.failed_login_count,
    }


async def record_failed_attempt_committed(user_id: str) -> dict:
    """
    This function records a failed login attempt on an independent, separately committed
    database session to ensure that the increment in failed login count survives
    the request transaction rollback performed by routers/execute.py on BastionError.
    It mirrors the _revoke_session_family out-of-band-commit pattern (Audit:
    lockout-via-execute / C2 sibling).

    Args:
        user_id (str): The id of the user that attempted to login.

    Returns:
        dict: The result of the record failed attempt operation.
    """
    from database import async_session
    async with async_session() as side:
        result = await record_failed_attempt(side, user_id)
        await side.commit()
        return result


async def check_lockout(db: AsyncSession, user_id: str) -> tuple[bool, str | None]:
    """Check if account is locked. Returns (is_locked, reason)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        return False, None

    if not user.locked_until:
        return False, None

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    locked_until = user.locked_until.replace(tzinfo=None)

    if now < locked_until:
        remaining = int((locked_until - now).total_seconds())
        return True, f"Account locked. Try again in {remaining} seconds."

    # Lock expired — reset
    user.locked_until = None
    user.failed_login_count = 0
    await db.flush()
    return False, None


async def clear_lockout(db: AsyncSession, user_id: str) -> None:
    """Clear lockout after successful login."""
    await db.execute(
        update(User).where(User.id == user_id).values(
            failed_login_count=0,
            failed_login_at=None,
            locked_until=None,
        )
    )
    await db.flush()
