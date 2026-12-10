"""Impossible travel detection — flag logins where the user appears to have
moved between two geographic locations faster than physically possible.

Complements services/geographic_session.py. The GeoSessionService in that
module handles per-session validation; this module provides an async function
suitable for use in auth hooks or the anomaly detection pipeline.

Usage:
    from services.impossible_travel import check_impossible_travel

    result = await check_impossible_travel(db, user_id, current_ip)
    if result["detected"]:
        # Trigger MFA step-up or block login
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from services.geographic_session import GeographicSession

logger = logging.getLogger("bastion.impossible_travel")

# Maximum speed considered physically possible (km/h).
MAX_SPEED_KMH = 950.0

_geo_session = GeographicSession()


async def check_impossible_travel(
    db: AsyncSession,
    user_id: str,
    current_ip: str,
    current_time: datetime | None = None,
) -> dict:
    """Check if the current login location is impossibly far from the last login.

    Returns:
        {
            "detected": bool,
            "reason": str,
            "previous_ip": str | None,
            "current_ip": str,
            "distance_km": float | None,
            "speed_kmh": float | None,
        }
    """
    if current_time is None:
        current_time = datetime.now(timezone.utc)

    current_loc = await _geo_session.get_geo_from_ip(current_ip)
    if current_loc is None or current_loc.latitude is None:
        return _result(False, "current_ip_not_geolocatable", None, current_ip, None, None)

    # Fetch last known IP for this user from login fingerprints
    try:
        row = (await db.execute(
            text(
                "SELECT ip, last_seen FROM login_fingerprints "
                "WHERE user_id = :uid ORDER BY last_seen DESC LIMIT 1"
            ),
            {"uid": user_id},
        )).fetchone()
    except Exception:
        row = None

    if not row:
        return _result(False, "no_previous_login", None, current_ip, None, None)

    prev_ip: str = row[0]
    prev_time_raw = row[1]

    if prev_ip == current_ip:
        return _result(False, "same_ip", prev_ip, current_ip, 0.0, 0.0)

    prev_loc = await _geo_session.get_geo_from_ip(prev_ip)
    if prev_loc is None or prev_loc.latitude is None:
        return _result(False, "previous_ip_not_geolocatable", prev_ip, current_ip, None, None)

    # Parse previous timestamp
    if isinstance(prev_time_raw, str):
        try:
            prev_time: datetime = datetime.fromisoformat(prev_time_raw)
        except ValueError:
            prev_time = datetime.now(timezone.utc)
    elif isinstance(prev_time_raw, datetime):
        prev_time = prev_time_raw
    else:
        prev_time = datetime.now(timezone.utc)

    if prev_time.tzinfo is None:
        prev_time = prev_time.replace(tzinfo=timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)

    elapsed_minutes = max(1.0, (current_time - prev_time).total_seconds() / 60)

    validation = _geo_session.impossible_travel(
        previous=prev_loc,
        current=current_loc,
        minutes_between=elapsed_minutes,
        max_kmh=MAX_SPEED_KMH,
    )

    detected = validation.suspicious
    speed_kmh: float | None = None
    distance_km = validation.distance_km
    if distance_km is not None:
        hours = elapsed_minutes / 60.0
        speed_kmh = round(distance_km / hours, 1) if hours > 0 else None

    return _result(
        detected,
        "impossible_speed" if detected else "speed_within_limits",
        prev_ip,
        current_ip,
        distance_km,
        speed_kmh,
    )


def _result(
    detected: bool,
    reason: str,
    previous_ip: str | None,
    current_ip: str,
    distance_km: float | None,
    speed_kmh: float | None,
) -> dict:
    return {
        "detected": detected,
        "reason": reason,
        "previous_ip": previous_ip,
        "current_ip": current_ip,
        "distance_km": distance_km,
        "speed_kmh": speed_kmh,
    }
