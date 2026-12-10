"""Session limits — concurrent session cap and idle timeout enforcement."""

from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func

from models.user import Session


# Defaults (can be overridden per-team or per-user in the future)
MAX_CONCURRENT_SESSIONS = 10
SESSION_IDLE_TIMEOUT_MINUTES = 480  # 8 hours


async def enforce_session_limit(
    db: AsyncSession, user_id: str, max_sessions: int = MAX_CONCURRENT_SESSIONS
) -> dict:
    """Check and enforce concurrent session limit.
    If over limit, revoke the oldest sessions to make room.
    Returns info about what happened.
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # Count active sessions
    result = await db.execute(
        select(func.count(Session.id)).where(
            Session.user_id == user_id,
            Session.revoked == False,
            Session.expires_at > now,
        )
    )
    count = result.scalar() or 0

    if count < max_sessions:
        return {"action": "none", "active_sessions": count, "limit": max_sessions}

    # Over limit — revoke oldest sessions to get back to limit - 1 (making room for new one)
    excess = count - max_sessions + 1
    oldest_result = await db.execute(
        select(Session.id).where(
            Session.user_id == user_id,
            Session.revoked == False,
            Session.expires_at > now,
        ).order_by(Session.created_at.asc()).limit(excess)
    )
    oldest_ids = [row[0] for row in oldest_result.all()]

    if oldest_ids:
        await db.execute(
            update(Session).where(Session.id.in_(oldest_ids)).values(revoked=True)
        )
        await db.flush()

    return {
        "action": "revoked_oldest",
        "revoked_count": len(oldest_ids),
        "active_sessions": count - len(oldest_ids),
        "limit": max_sessions,
    }


async def get_session_count(db: AsyncSession, user_id: str) -> int:
    """Return number of currently active (non-revoked, non-expired) sessions."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    result = await db.execute(
        select(func.count(Session.id)).where(
            Session.user_id == user_id,
            Session.revoked == False,
            Session.expires_at > now,
        )
    )
    return result.scalar() or 0


async def check_idle_timeout(
    db: AsyncSession, session_id: str, idle_minutes: int = SESSION_IDLE_TIMEOUT_MINUTES
) -> bool:
    """Check if a session has been idle too long. Returns True if still valid."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session or session.revoked:
        return False

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    # Use last_active_at if we add it, otherwise fall back to created_at
    last_activity = session.created_at
    if last_activity.tzinfo is None:
        last_activity = last_activity.replace(tzinfo=timezone.utc)

    if (now - last_activity) > timedelta(minutes=idle_minutes):
        session.revoked = True
        await db.flush()
        return False

    return True
