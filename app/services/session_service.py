"""Session management service — list, revoke, and inspect user sessions."""
import logging
from datetime import UTC, datetime

from models.user import Session
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import NotFoundError

# Cap the number of sessions returned in one listing (NXT-37): revoked sessions
# accumulate over a user's lifetime, so the unbounded read could load thousands.
# The newest SESSION_LIST_CAP cover every realistic UI/audit need; the composite
# (user_id, created_at) index on sessions makes this ordered slice index-only.
SESSION_LIST_CAP = 200


async def list_sessions(
    db: AsyncSession,
    user_id: str,
    include_revoked: bool = False,
    limit: int = SESSION_LIST_CAP,
) -> list[dict]:
    """List a user's sessions, newest first (capped at *limit*)."""
    query = select(Session).where(Session.user_id == user_id)
    if not include_revoked:
        query = query.where(Session.revoked == False)
    query = query.order_by(Session.created_at.desc()).limit(limit)
    result = await db.execute(query)
    sessions = result.scalars().all()

    now = datetime.now(UTC).replace(tzinfo=None)
    return [
        {
            "id": s.id,
            "ip_address": s.ip_address,
            "device_info": s.device_info,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "expires_at": s.expires_at.isoformat() if s.expires_at else None,
            "revoked": s.revoked,
            "is_expired": s.expires_at < now if s.expires_at else False,
        }
        for s in sessions
    ]


async def get_session(db: AsyncSession, session_id: str, user_id: str) -> dict:
    """Get a single session by ID (must belong to user)."""
    result = await db.execute(
        select(Session).where(Session.id == session_id, Session.user_id == user_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise NotFoundError("Session", session_id)

    now = datetime.now(UTC).replace(tzinfo=None)
    return {
        "id": session.id,
        "ip_address": session.ip_address,
        "device_info": session.device_info,
        "created_at": session.created_at.isoformat() if session.created_at else None,
        "expires_at": session.expires_at.isoformat() if session.expires_at else None,
        "revoked": session.revoked,
        "is_expired": session.expires_at < now if session.expires_at else False,
    }


async def revoke_session(
    db: AsyncSession,
    session_id: str,
    user_id: str,
) -> dict:
    """Revoke a specific session. Returns the revoked session info."""
    result = await db.execute(
        select(Session).where(
            Session.id == session_id,
            Session.user_id == user_id,
            Session.revoked == False,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise NotFoundError("Session", session_id)

    session.revoked = True
    await db.flush()

    # Best-effort fan-out to the revocation WebSocket stream (Keep listens here).
    try:
        from services.revocation_hub import publish_session_revoked
        await publish_session_revoked(session.id, session.user_id)
    except Exception:
        # Hub failures must never block a revoke -- swallow.
        logging.getLogger(__name__).debug("ignored error", exc_info=True)

    return {
        "id": session.id,
        "revoked": True,
    }


async def revoke_all_sessions(
    db: AsyncSession,
    user_id: str,
    except_session_id: str | None = None,
) -> dict:
    """Revoke all active sessions for a user, optionally keeping one."""
    query = (
        update(Session)
        .where(Session.user_id == user_id, Session.revoked == False)
        .values(revoked=True)
    )
    if except_session_id:
        query = query.where(Session.id != except_session_id)

    # Capture the about-to-be-revoked ids BEFORE we flip the flag so we can
    # publish them to the revocation stream after the update lands.
    pre_select = select(Session.id).where(
        Session.user_id == user_id, Session.revoked == False
    )
    if except_session_id:
        pre_select = pre_select.where(Session.id != except_session_id)
    pre_ids = [row[0] for row in (await db.execute(pre_select)).all()]

    result = await db.execute(query)
    await db.flush()

    # Best-effort fan-out (per-session) to the revocation WebSocket stream.
    try:
        from services.revocation_hub import publish_session_revoked
        for sid in pre_ids:
            await publish_session_revoked(sid, user_id)
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)

    return {
        "revoked_count": result.rowcount,
        "kept_session_id": except_session_id,
    }


async def count_active_sessions(db: AsyncSession, user_id: str) -> int:
    """Count non-revoked, non-expired sessions for a user."""
    now = datetime.now(UTC).replace(tzinfo=None)
    result = await db.execute(
        select(func.count(Session.id)).where(
            Session.user_id == user_id,
            Session.revoked == False,
            Session.expires_at > now,
        )
    )
    return result.scalar() or 0


async def cleanup_expired_sessions(db: AsyncSession, user_id: str | None = None) -> int:
    """Revoke all expired sessions. Optionally scoped to one user."""
    now = datetime.now(UTC).replace(tzinfo=None)
    query = (
        update(Session)
        .where(Session.expires_at < now, Session.revoked == False)
        .values(revoked=True)
    )
    if user_id:
        query = query.where(Session.user_id == user_id)

    result = await db.execute(query)
    await db.flush()
    return result.rowcount


async def find_session_by_token_hash(
    db: AsyncSession, refresh_token_hash: str
) -> Session | None:
    """Find an active session by its refresh token hash."""
    result = await db.execute(
        select(Session).where(
            Session.refresh_token_hash == refresh_token_hash,
            Session.revoked == False,
        )
    )
    return result.scalar_one_or_none()
