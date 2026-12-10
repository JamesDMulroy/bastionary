"""Session analytics — aggregate metrics across all sessions."""

from collections import Counter
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from models.user import Session


async def get_session_analytics(db: AsyncSession, days: int = 30) -> dict:
    """Return aggregate session analytics for the given time window."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    cutoff = now - timedelta(days=days)

    # Active (non-revoked, non-expired) session count
    active_q = select(func.count(Session.id)).where(
        Session.revoked == False, Session.expires_at > now
    )
    active_count = (await db.execute(active_q)).scalar() or 0

    # All sessions in window for duration / daily / hourly stats
    window_q = select(
        Session.created_at, Session.expires_at, Session.revoked, Session.ip_address
    ).where(Session.created_at >= cutoff)
    rows = (await db.execute(window_q)).all()

    # Avg session duration (created_at → expires_at for ended/revoked sessions)
    durations = []
    for created, expires, revoked, _ in rows:
        if created and expires:
            durations.append((expires - created).total_seconds())
    avg_duration_sec = sum(durations) / len(durations) if durations else 0.0

    # Sessions per day
    day_counts: Counter[str] = Counter()
    hour_counts: Counter[int] = Counter()
    ip_counts: Counter[str] = Counter()
    for created, _, _, ip in rows:
        if created:
            day_counts[created.strftime("%Y-%m-%d")] += 1
            hour_counts[created.hour] += 1
        if ip:
            ip_counts[ip] += 1

    total_days = max(len(day_counts), 1)
    sessions_per_day = len(rows) / total_days
    peak_hour = max(hour_counts, key=hour_counts.get, default=None)

    # Geographic distribution (top IPs as proxy — real GeoIP is external)
    geo_dist = [{"ip": ip, "count": c} for ip, c in ip_counts.most_common(10)]

    return {
        "active_sessions": active_count,
        "total_in_window": len(rows),
        "window_days": days,
        "avg_duration_seconds": round(avg_duration_sec, 1),
        "sessions_per_day": round(sessions_per_day, 2),
        "peak_hour_utc": peak_hour,
        "geographic_distribution": geo_dist,
    }
