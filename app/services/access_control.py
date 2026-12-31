"""IP-based access control with CIDR support, temporary bans, and rate limit tiers."""

import ipaddress
import logging
from datetime import UTC, datetime, timedelta

from models.access_control import AccessBan, AccessLog, AccessRule
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings

logger = logging.getLogger("bastion.access_control")

# Ban escalation durations in minutes: 1st offense, 2nd, 3rd, 4th+
BAN_ESCALATION = [1, 5, 30, 1440]

# Failed auth attempts before auto-ban
FAILED_AUTH_THRESHOLD = 5

# Window for counting failed attempts (seconds)
FAILED_AUTH_WINDOW = 300

# Simple country-to-IP-block table (first octet heuristics for demo;
# in production replace with a MaxMind GeoIP2 lookup)
COUNTRY_BLOCKS: dict[str, list[str]] = {}

# Admin override IPs — always allowed regardless of rules
ADMIN_OVERRIDE_IPS: set[str] = {"127.0.0.1", "::1"}

# Rate limit tiers: (requests_per_hour, window_seconds)
# enterprise = 0 means unlimited (no rate limit enforced)
RATE_LIMIT_TIERS: dict[str, tuple[int, int]] = {
    # Self-hosters set these with BASTION_RATE_LIMIT_ANONYMOUS_PER_HOUR and
    # BASTION_RATE_LIMIT_USER_PER_HOUR. "free" is any signed-in person.
    "anonymous": (get_settings().rate_limit_anonymous_per_hour, 3600),
    "free":      (get_settings().rate_limit_user_per_hour, 3600),
    "pro":       (1000, 3600),     # 1,000 req/hr
    "enterprise": (0, 3600),       # unlimited
    "admin":     (0, 3600),        # unlimited
}


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _ip_matches_cidr(ip: str, cidr: str) -> bool:
    """Check if an IP address falls within a CIDR range or matches exactly."""
    try:
        addr = ipaddress.ip_address(ip)
        network = ipaddress.ip_network(cidr, strict=False)
        return addr in network
    except ValueError:
        return ip == cidr


def _ban_duration_minutes(ban_count: int) -> int:
    """Return escalating ban duration based on offense count."""
    idx = min(ban_count, len(BAN_ESCALATION)) - 1
    return BAN_ESCALATION[max(0, idx)]


def get_rate_limit_for_tier(tier: str | None) -> tuple[int, int]:
    """Return (max_requests, window_seconds) for a given rate-limit tier.

    A max_requests of 0 means unlimited (caller should skip enforcement).
    """
    if tier and tier in RATE_LIMIT_TIERS:
        return RATE_LIMIT_TIERS[tier]
    return RATE_LIMIT_TIERS["anonymous"]


class AccessControlService:
    """IP-based access control with DB-backed rules, bans, and logging."""

    # --- Rule management ---

    @staticmethod
    async def list_rules(db: AsyncSession) -> list[dict]:
        result = await db.execute(
            select(AccessRule).order_by(desc(AccessRule.created_at))
        )
        rules = result.scalars().all()
        return [
            {
                "id": r.id,
                "rule_type": r.rule_type,
                "ip_or_cidr": r.ip_or_cidr,
                "reason": r.reason,
                "created_by": r.created_by,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rules
        ]

    @staticmethod
    async def create_rule(
        db: AsyncSession,
        rule_type: str,
        ip_or_cidr: str,
        reason: str = "",
        created_by: str | None = None,
    ) -> dict:
        # Validate CIDR/IP
        try:
            ipaddress.ip_network(ip_or_cidr, strict=False)
        except ValueError:
            raise ValueError(f"Invalid IP or CIDR: {ip_or_cidr}")

        if rule_type not in ("whitelist", "blacklist"):
            raise ValueError("rule_type must be 'whitelist' or 'blacklist'")

        rule = AccessRule(
            rule_type=rule_type,
            ip_or_cidr=ip_or_cidr,
            reason=reason,
            created_by=created_by,
        )
        db.add(rule)
        await db.flush()
        logger.info("access_rule_created type=%s cidr=%s by=%s", rule_type, ip_or_cidr, created_by)
        return {
            "id": rule.id,
            "rule_type": rule.rule_type,
            "ip_or_cidr": rule.ip_or_cidr,
            "reason": rule.reason,
            "created_by": rule.created_by,
            "created_at": rule.created_at.isoformat() if rule.created_at else None,
        }

    @staticmethod
    async def delete_rule(db: AsyncSession, rule_id: str) -> bool:
        result = await db.execute(
            delete(AccessRule).where(AccessRule.id == rule_id)
        )
        deleted = result.rowcount > 0
        if deleted:
            logger.info("access_rule_deleted id=%s", rule_id)
        return deleted

    # --- Ban management ---

    @staticmethod
    async def list_bans(db: AsyncSession, active_only: bool = True) -> list[dict]:
        q = select(AccessBan).order_by(desc(AccessBan.created_at))
        if active_only:
            q = q.where(AccessBan.expires_at > _now())
        result = await db.execute(q)
        bans = result.scalars().all()
        return [
            {
                "id": b.id,
                "ip": b.ip,
                "reason": b.reason,
                "ban_count": b.ban_count,
                "expires_at": b.expires_at.isoformat() if b.expires_at else None,
                "created_at": b.created_at.isoformat() if b.created_at else None,
            }
            for b in bans
        ]

    @staticmethod
    async def unban_ip(db: AsyncSession, ip: str) -> bool:
        result = await db.execute(
            delete(AccessBan).where(AccessBan.ip == ip)
        )
        if result.rowcount > 0:
            logger.info("ip_unbanned ip=%s", ip)
            return True
        return False

    @staticmethod
    async def record_failed_auth(db: AsyncSession, ip: str) -> bool:
        """Record a failed auth attempt. Returns True if IP was banned."""
        if ip in ADMIN_OVERRIDE_IPS:
            return False

        # Count recent failures from access logs
        cutoff = _now() - timedelta(seconds=FAILED_AUTH_WINDOW)
        result = await db.execute(
            select(func.count()).select_from(AccessLog).where(
                AccessLog.ip == ip,
                AccessLog.action == "block",
                AccessLog.reason.like("failed_auth%"),
                AccessLog.timestamp > cutoff,
            )
        )
        recent_failures = result.scalar() or 0

        # Log this failure
        log = AccessLog(ip=ip, action="block", reason="failed_auth", endpoint="/auth/login")
        db.add(log)

        if recent_failures + 1 >= FAILED_AUTH_THRESHOLD:
            # Check existing ban to get count for escalation
            existing = await db.execute(
                select(AccessBan).where(AccessBan.ip == ip)
            )
            existing_ban = existing.scalar_one_or_none()

            if existing_ban:
                existing_ban.ban_count += 1
                duration = _ban_duration_minutes(existing_ban.ban_count)
                existing_ban.expires_at = _now() + timedelta(minutes=duration)
                existing_ban.reason = f"auto_ban: {existing_ban.ban_count} offenses, {duration}min"
                logger.warning(
                    "ip_banned_escalated ip=%s count=%d duration=%dm",
                    ip, existing_ban.ban_count, duration,
                )
            else:
                duration = _ban_duration_minutes(1)
                ban = AccessBan(
                    ip=ip,
                    reason=f"auto_ban: 1st offense, {duration}min",
                    ban_count=1,
                    expires_at=_now() + timedelta(minutes=duration),
                )
                db.add(ban)
                logger.warning("ip_banned ip=%s duration=%dm", ip, duration)

            ban_log = AccessLog(ip=ip, action="ban", reason=f"auto_ban_after_{recent_failures + 1}_failures")
            db.add(ban_log)
            await db.flush()
            return True

        await db.flush()
        return False

    # --- IP checking ---

    @staticmethod
    async def check_ip(db: AsyncSession, ip: str, endpoint: str = "") -> tuple[bool, str]:
        """Check if an IP is allowed. Returns (allowed, reason)."""

        # Admin override always passes
        if ip in ADMIN_OVERRIDE_IPS:
            return True, "admin_override"

        # Check active bans first
        result = await db.execute(
            select(AccessBan).where(
                AccessBan.ip == ip,
                AccessBan.expires_at > _now(),
            )
        )
        ban = result.scalar_one_or_none()
        if ban:
            reason = f"banned: {ban.reason} (expires {ban.expires_at.isoformat()})"
            await AccessControlService._log(db, ip, "block", reason, endpoint)
            return False, reason

        # Fetch all rules
        result = await db.execute(select(AccessRule))
        rules = result.scalars().all()

        # Check whitelist first — if ANY whitelist rules exist, IP must match one
        whitelists = [r for r in rules if r.rule_type == "whitelist"]
        blacklists = [r for r in rules if r.rule_type == "blacklist"]

        # Blacklist check
        for rule in blacklists:
            if _ip_matches_cidr(ip, rule.ip_or_cidr):
                reason = f"blacklisted: {rule.reason or rule.ip_or_cidr}"
                await AccessControlService._log(db, ip, "block", reason, endpoint)
                return False, reason

        # Whitelist check — if whitelists exist, IP must match at least one
        if whitelists:
            matched = any(_ip_matches_cidr(ip, r.ip_or_cidr) for r in whitelists)
            if not matched:
                reason = "not_in_whitelist"
                await AccessControlService._log(db, ip, "block", reason, endpoint)
                return False, reason

        # Country block check
        for country, cidrs in COUNTRY_BLOCKS.items():
            for cidr in cidrs:
                if _ip_matches_cidr(ip, cidr):
                    reason = f"country_blocked: {country}"
                    await AccessControlService._log(db, ip, "block", reason, endpoint)
                    return False, reason

        await AccessControlService._log(db, ip, "allow", "passed_all_checks", endpoint)
        return True, "allowed"

    # --- Logging ---

    @staticmethod
    async def _log(db: AsyncSession, ip: str, action: str, reason: str, endpoint: str) -> None:
        log = AccessLog(ip=ip, action=action, reason=reason, endpoint=endpoint)
        db.add(log)
        # Don't flush here — caller manages the session

    @staticmethod
    async def get_logs(
        db: AsyncSession,
        ip: str | None = None,
        action: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict:
        q = select(AccessLog).order_by(desc(AccessLog.timestamp))
        count_q = select(func.count()).select_from(AccessLog)

        if ip:
            q = q.where(AccessLog.ip == ip)
            count_q = count_q.where(AccessLog.ip == ip)
        if action:
            q = q.where(AccessLog.action == action)
            count_q = count_q.where(AccessLog.action == action)

        total_result = await db.execute(count_q)
        total = total_result.scalar() or 0

        q = q.offset(offset).limit(limit)
        result = await db.execute(q)
        logs = result.scalars().all()

        return {
            "logs": [
                {
                    "id": l.id,
                    "ip": l.ip,
                    "action": l.action,
                    "reason": l.reason,
                    "endpoint": l.endpoint,
                    "timestamp": l.timestamp.isoformat() if l.timestamp else None,
                }
                for l in logs
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    @staticmethod
    async def get_stats(db: AsyncSession) -> dict:
        """Aggregate stats: top blocked IPs, ban counts, action breakdown."""
        now = _now()

        # Action breakdown
        action_result = await db.execute(
            select(AccessLog.action, func.count())
            .group_by(AccessLog.action)
        )
        action_counts = {row[0]: row[1] for row in action_result.all()}

        # Top blocked IPs (last 24h)
        cutoff_24h = now - timedelta(hours=24)
        top_blocked = await db.execute(
            select(AccessLog.ip, func.count().label("cnt"))
            .where(AccessLog.action == "block", AccessLog.timestamp > cutoff_24h)
            .group_by(AccessLog.ip)
            .order_by(desc("cnt"))
            .limit(20)
        )
        top_blocked_ips = [{"ip": row[0], "count": row[1]} for row in top_blocked.all()]

        # Active bans
        active_bans_result = await db.execute(
            select(func.count()).select_from(AccessBan).where(AccessBan.expires_at > now)
        )
        active_bans = active_bans_result.scalar() or 0

        # Total rules
        rules_result = await db.execute(
            select(AccessRule.rule_type, func.count()).group_by(AccessRule.rule_type)
        )
        rule_counts = {row[0]: row[1] for row in rules_result.all()}

        return {
            "action_counts": action_counts,
            "top_blocked_ips_24h": top_blocked_ips,
            "active_bans": active_bans,
            "rule_counts": rule_counts,
            "rate_limit_tiers": {
                tier: {"max_requests": limit, "window_seconds": window}
                for tier, (limit, window) in RATE_LIMIT_TIERS.items()
            },
        }

    # --- Country blocking ---

    @staticmethod
    def add_country_block(country_code: str, cidrs: list[str]) -> None:
        """Add CIDR ranges to block for a country code."""
        COUNTRY_BLOCKS[country_code] = cidrs
        logger.info("country_block_added country=%s cidrs=%d", country_code, len(cidrs))

    @staticmethod
    def remove_country_block(country_code: str) -> bool:
        if country_code in COUNTRY_BLOCKS:
            del COUNTRY_BLOCKS[country_code]
            logger.info("country_block_removed country=%s", country_code)
            return True
        return False

    # --- Admin override management ---

    @staticmethod
    def add_admin_override(ip: str) -> None:
        ADMIN_OVERRIDE_IPS.add(ip)
        logger.info("admin_override_added ip=%s", ip)

    @staticmethod
    def remove_admin_override(ip: str) -> None:
        ADMIN_OVERRIDE_IPS.discard(ip)
        logger.info("admin_override_removed ip=%s", ip)
