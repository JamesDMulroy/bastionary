"""Login history service — track and query recent login events."""


from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_

from models.audit import AuditLog


# Login-related command codes to track
LOGIN_COMMANDS = {
    "AUTH.LOGIN", "AUTH.SOCIAL_GOOGLE", "AUTH.SOCIAL_GITHUB",
    "AUTH.SOCIAL_DISCORD", "AUTH.SOCIAL_TWITTER",
    "AUTH.SOCIAL_LINKEDIN", "AUTH.SOCIAL_SLACK",
    "AUTH.MAGIC_LINK_VERIFY", "AUTH.MFA_VERIFY",
    "AUTH.OTP_LOGIN",
}


async def get_login_history(
    db: AsyncSession,
    user_id: int,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    """Get recent login events for a user from the audit log."""
    query = (
        select(AuditLog)
        .where(
            and_(
                AuditLog.user_id == user_id,
                AuditLog.command.in_(LOGIN_COMMANDS),
            )
        )
        .order_by(desc(AuditLog.created_at))
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(query)
    entries = result.scalars().all()

    return [
        {
            "id": entry.id,
            "command": entry.command,
            "ip_address": entry.ip_address,
            "user_agent": getattr(entry, "user_agent", ""),
            "result": entry.result,
            "timestamp": entry.created_at.isoformat() if entry.created_at else None,
        }
        for entry in entries
    ]


async def detect_suspicious_login(
    db: AsyncSession,
    user_id: int,
    current_ip: str,
    current_ua: str,
) -> dict:
    """Detect suspicious login patterns.

    Checks for:
    - New IP address (never seen before for this user)
    - New device/user-agent (never seen before)
    - Rapid logins from different IPs (impossible travel)
    """
    alerts = []

    # Get last 50 logins for this user
    history = await get_login_history(db, user_id, limit=50)

    if not history:
        return {"suspicious": False, "alerts": [], "risk_level": "low"}

    known_ips = {h["ip_address"] for h in history if h["ip_address"]}
    known_uas = {h["user_agent"] for h in history if h["user_agent"]}

    # Check new IP
    if current_ip and current_ip not in known_ips:
        alerts.append({
            "type": "new_ip",
            "message": f"Login from new IP address: {current_ip}",
            "severity": "medium",
        })

    # Check new device
    if current_ua and current_ua not in known_uas:
        alerts.append({
            "type": "new_device",
            "message": "Login from new device/browser",
            "severity": "low",
        })

    # Check rapid IP changes (2+ different IPs in last 5 logins)
    recent_ips = {h["ip_address"] for h in history[:5] if h["ip_address"]}
    if current_ip:
        recent_ips.add(current_ip)
    if len(recent_ips) >= 3:
        alerts.append({
            "type": "rapid_ip_change",
            "message": f"Logins from {len(recent_ips)} different IPs in recent history",
            "severity": "high",
        })

    risk_level = "low"
    if any(a["severity"] == "high" for a in alerts):
        risk_level = "high"
    elif any(a["severity"] == "medium" for a in alerts):
        risk_level = "medium"

    return {
        "suspicious": len(alerts) > 0,
        "alerts": alerts,
        "risk_level": risk_level,
    }
