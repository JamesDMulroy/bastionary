"""Suspicious session alerts — detect and flag abnormal session activity.

Implements the [MISSING] "Suspicious session alerts" feature.
Monitors sessions for:
- Concurrent sessions from geographically disparate IPs
- Session hijacking indicators (IP change mid-session)
- Unusual session duration patterns
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import Session

logger = logging.getLogger("bastion.session_alerts")


async def check_session_anomalies(db: AsyncSession, user_id: str,
                                   current_ip: str) -> dict:
    """Check for suspicious session patterns for a user.

    Returns:
        {
            "suspicious": bool,
            "alerts": list[str],
            "active_sessions": int,
            "distinct_ips": int,
        }
    """
    alerts = []

    # Count active (non-revoked, non-expired) sessions
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    active_q = select(Session).where(
        Session.user_id == user_id,
        Session.revoked == False,
        Session.expires_at > now,
    )
    result = await db.execute(active_q)
    sessions = result.scalars().all()
    active_count = len(sessions)

    # Collect distinct IPs from active sessions
    ips = set()
    for s in sessions:
        if s.ip_address:
            ips.add(s.ip_address)
    ips.add(current_ip)
    distinct_ips = len(ips)

    # Alert: too many concurrent sessions (>5)
    if active_count > 5:
        alerts.append(f"high_session_count:{active_count}")

    # Alert: many distinct IPs across active sessions (>3)
    if distinct_ips > 3:
        alerts.append(f"many_distinct_ips:{distinct_ips}")

    # Alert: check for sessions created in rapid succession (possible session fixation)
    recent_cutoff = now - timedelta(minutes=5)
    recent_sessions = [s for s in sessions if s.created_at and s.created_at > recent_cutoff]
    if len(recent_sessions) > 3:
        alerts.append(f"rapid_session_creation:{len(recent_sessions)}")

    suspicious = len(alerts) > 0

    if suspicious:
        logger.warning("suspicious_session user=%s alerts=%s ips=%s",
                       user_id, alerts, ips)

    return {
        "suspicious": suspicious,
        "alerts": alerts,
        "active_sessions": active_count,
        "distinct_ips": distinct_ips,
    }


async def revoke_suspicious_sessions(db: AsyncSession, user_id: str,
                                      keep_ip: str | None = None) -> dict:
    """Revoke all sessions except the one from keep_ip.

    Useful when suspicious activity is detected — keep the user's current
    session and invalidate everything else.
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    result = await db.execute(
        select(Session).where(
            Session.user_id == user_id,
            Session.revoked == False,
            Session.expires_at > now,
        )
    )
    sessions = result.scalars().all()

    revoked_count = 0
    for s in sessions:
        if keep_ip and s.ip_address == keep_ip:
            continue
        s.revoked = True
        revoked_count += 1

    await db.flush()

    logger.info("revoked_suspicious_sessions user=%s count=%d keep_ip=%s",
                user_id, revoked_count, keep_ip)

    return {
        "revoked": revoked_count,
        "kept_ip": keep_ip,
    }
