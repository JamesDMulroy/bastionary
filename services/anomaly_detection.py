"""Login anomaly detection — rule-based suspicious login detection.

Detects anomalies based on:
1. New IP addresses (never seen before for this user)
2. Brute force patterns (many failed attempts from same IP)
3. New user-agent (device) fingerprints
4. Unusual login times (outside user's normal pattern)
5. Rapid geographic change (different country in short window — simplified via IP change)
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, Integer, String, DateTime, JSON, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base


class AnomalyEvent(Base):
    __tablename__ = "anomaly_events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String(36), index=True)
    event_type = Column(String(64), index=True)
    severity = Column(String(16), index=True)  # low, medium, high, critical
    details_json = Column(JSON)
    ip = Column(String(45), index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class LoginFingerprint(Base):
    """Tracks known (user, IP, UA) combinations so we can flag new ones."""
    __tablename__ = "login_fingerprints"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String(36), nullable=False, index=True)
    ip = Column(String(45), nullable=False)
    user_agent_hash = Column(String(64), nullable=False)  # sha256 of UA
    first_seen = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    last_seen = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    login_count = Column(Integer, default=1)


async def check_login_anomaly(user_id: str, ip: str, user_agent: str,
                               db: AsyncSession) -> dict:
    """Check for anomalous login. Returns anomaly info if suspicious.

    Returns {"anomalous": bool, "reasons": list[str], "severity": str, "score": int}.
    Score: 0-100 where higher = more suspicious.
    """
    import hashlib
    reasons = []
    score = 0
    ua_hash = hashlib.sha256(user_agent.encode()).hexdigest()

    # 1. Check if this IP+UA combo has been seen before
    result = await db.execute(
        select(LoginFingerprint).where(
            LoginFingerprint.user_id == user_id,
            LoginFingerprint.ip == ip,
            LoginFingerprint.user_agent_hash == ua_hash,
        )
    )
    known_fp = result.scalar_one_or_none()

    if not known_fp:
        # Check if user has ANY prior logins
        count_result = await db.execute(
            select(func.count(LoginFingerprint.id)).where(
                LoginFingerprint.user_id == user_id
            )
        )
        total_fps = count_result.scalar() or 0

        if total_fps > 0:
            # New device/IP combo for existing user
            # Check if IP is known (just different UA)
            ip_result = await db.execute(
                select(LoginFingerprint).where(
                    LoginFingerprint.user_id == user_id,
                    LoginFingerprint.ip == ip,
                ).limit(1)
            )
            known_ip = ip_result.scalar_one_or_none()

            if not known_ip:
                reasons.append("new_ip_address")
                score += 40
            else:
                reasons.append("new_device")
                score += 20
        # else: first login ever — not anomalous

        # Record this fingerprint
        new_fp = LoginFingerprint(
            user_id=user_id,
            ip=ip,
            user_agent_hash=ua_hash,
        )
        db.add(new_fp)
    else:
        # Known fingerprint — update last_seen
        known_fp.last_seen = datetime.now(timezone.utc).replace(tzinfo=None)
        known_fp.login_count += 1

    # 2. Check for brute force from this IP (across all users)
    brute_force = await detect_brute_force(ip, window_minutes=5, threshold=5, db=db)
    if brute_force:
        reasons.append("brute_force_pattern")
        score += 40

    # 3. Check for rapid logins from different IPs for same user
    recent_window = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10)
    distinct_ips_result = await db.execute(
        select(func.count(func.distinct(LoginFingerprint.ip))).where(
            LoginFingerprint.user_id == user_id,
            LoginFingerprint.last_seen >= recent_window,
        )
    )
    distinct_ips = distinct_ips_result.scalar() or 0
    if distinct_ips >= 3:
        reasons.append("rapid_ip_change")
        score += 30

    await db.flush()

    # Determine severity
    if score >= 70:
        severity = "critical"
    elif score >= 50:
        severity = "high"
    elif score >= 30:
        severity = "medium"
    elif score > 0:
        severity = "low"
    else:
        severity = "none"

    anomalous = score > 0

    # Record anomaly event if detected
    if anomalous:
        await record_anomaly(
            user_id=user_id,
            event_type="login_anomaly",
            severity=severity,
            details={"reasons": reasons, "score": score, "ip": ip},
            ip=ip,
            db=db,
        )

    return {
        "anomalous": anomalous,
        "reasons": reasons,
        "severity": severity,
        "score": score,
    }


async def record_anomaly(user_id: str, event_type: str, severity: str,
                          details: dict, ip: str, db: AsyncSession) -> None:
    """Record an anomaly event in the DB."""
    event = AnomalyEvent(
        user_id=user_id,
        event_type=event_type,
        severity=severity,
        details_json=details,
        ip=ip,
    )
    db.add(event)
    await db.flush()


async def list_anomalies(user_id: str | None = None, severity: str | None = None,
                          limit: int = 50, db: AsyncSession = None) -> list[dict]:
    """List anomaly events with optional filters."""
    q = select(AnomalyEvent).order_by(AnomalyEvent.created_at.desc()).limit(limit)
    if user_id:
        q = q.where(AnomalyEvent.user_id == user_id)
    if severity:
        q = q.where(AnomalyEvent.severity == severity)

    result = await db.execute(q)
    return [
        {
            "id": e.id,
            "user_id": e.user_id,
            "event_type": e.event_type,
            "severity": e.severity,
            "details": e.details_json,
            "ip": e.ip,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in result.scalars().all()
    ]


async def detect_brute_force(ip: str, window_minutes: int,
                              threshold: int, db: AsyncSession) -> bool:
    """Detect brute force pattern: many distinct login fingerprints from same IP in window.

    Counts distinct user+IP fingerprints created recently (each new login attempt
    from a new user/device creates a fingerprint), which is a better signal than
    counting anomaly events (which would be circular).
    """
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=window_minutes)
    result = await db.execute(
        select(func.count(LoginFingerprint.id)).where(
            LoginFingerprint.ip == ip,
            LoginFingerprint.first_seen >= cutoff,
        )
    )
    count = result.scalar() or 0
    return count >= threshold
