"""Per-command rate limiting middleware for the command-bus router layer.

Provides command-specific and command-category rate limits on top of the HTTP middleware layer.
This allows fine-grained control over sensitive operations (e.g., 1 PAYMENT.CHARGE/min/org).

Architecture:
- RateLimitConfig: registry of command -> (max_requests, window_seconds)
- Sliding window counter: same mechanism as HTTP middleware (SlidingWindowCounter)
- Async check function: check_command_rate_limit(user_id, org_id, command)
- Integration point: called at the top of routers/execute.py dispatch_command()
"""

import logging
import os
import time
import threading
from collections import defaultdict
from typing import Optional

logger = logging.getLogger("bastion.command_rate_limiter")


# ── Sliding Window Storage ────────────────────────────────────────────────────

class SlidingWindowCounter:
    """Thread-safe sliding window rate limiter using timestamp lists."""

    def __init__(self):
        self._windows: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def hit(self, key: str, now: float, window_seconds: int, max_requests: int) -> tuple[bool, int, float]:
        """Record a hit and check if the limit is exceeded.

        Returns:
            (allowed, remaining, reset_at)
        """
        cutoff = now - window_seconds

        with self._lock:
            # Prune expired timestamps
            timestamps = self._windows[key]
            self._windows[key] = timestamps = [t for t in timestamps if t > cutoff]

            if len(timestamps) >= max_requests:
                reset_at = timestamps[0] + window_seconds
                remaining = 0
                return False, remaining, reset_at

            timestamps.append(now)
            remaining = max_requests - len(timestamps)
            reset_at = now + window_seconds
            return True, remaining, reset_at

    def cleanup(self, now: float, max_age: int = 3700):
        """Remove keys with no recent timestamps. Call periodically."""
        cutoff = now - max_age
        with self._lock:
            dead_keys = [k for k, v in self._windows.items() if not v or v[-1] < cutoff]
            for k in dead_keys:
                del self._windows[k]


# Singleton storage
_counter = SlidingWindowCounter()
_last_cleanup = 0.0


# ── Shared (Redis) window with in-memory fallback ───────────────────────────
# The bare in-memory _counter above is PER GUNICORN WORKER, so with N workers a
# "5 logins/min" limit effectively became ~5*N/min. When BASTION_REDIS_URL is
# set we record hits in a Redis sorted set so the window is SHARED across all
# workers; if Redis is unset or unreachable we fall back to the per-worker
# in-memory counter (single-worker dev behaviour is unchanged). Mirrors the
# Redis-or-fallback approach in middleware/rate_limit.py.

def _command_redis_client():
    """Bastion Redis client (None when unset/unavailable)."""
    url = os.environ.get('BASTION_REDIS_URL')
    if not url:
        return None
    try:
        import redis
    except Exception:
        return None
    try:
        return redis.Redis.from_url(url, socket_timeout=0.5, socket_connect_timeout=0.5)
    except Exception:
        return None


def _redis_sliding_window(client, key, now, window_seconds, max_requests):
    """Redis-backed sliding window (sorted set) so the rate-limit window is
    SHARED across gunicorn workers. Returns (allowed, remaining, reset_at).
    Falls back to the per-worker in-memory _counter.hit on ANY redis error so a
    redis outage never blocks traffic."""
    redis_key = "bastionary:cmdrl:" + key
    try:
        pipe = client.pipeline()
        pipe.zremrangebyscore(redis_key, 0, now - window_seconds)
        pipe.zcard(redis_key)
        results = pipe.execute()
        count = results[1]
        if count >= max_requests:
            oldest = client.zrange(redis_key, 0, 0, withscores=True)
            reset_at = (oldest[0][1] + window_seconds) if oldest else (now + window_seconds)
            return (False, 0, reset_at)
        pipe2 = client.pipeline()
        pipe2.zadd(redis_key, {str(now): now})
        pipe2.expire(redis_key, int(window_seconds) + 5)
        pipe2.execute()
        remaining = max(0, max_requests - count - 1)
        return (True, remaining, now + window_seconds)
    except Exception:
        logger.warning("command_rate_limiter redis error, falling back to in-memory")
        return _counter.hit(key, now, window_seconds, max_requests)


def _hit_shared(key, now, window_seconds, max_requests):
    """Record a hit against the shared (Redis) window when available, else the
    per-worker in-memory counter. Single-worker dev behaviour is identical to
    the pure in-memory path."""
    client = _command_redis_client()
    if client is not None:
        return _redis_sliding_window(client, key, now, window_seconds, max_requests)
    return _counter.hit(key, now, window_seconds, max_requests)

# ── Command Limit Registry ────────────────────────────────────────────────────

# Maps command -> (max_requests, window_seconds)
# Supports wildcards: "AUTH.*" matches "AUTH.LOGIN", "AUTH.MFA", etc.
_command_limits: dict[str, tuple[int, int]] = {
    "AUTH.LOGIN": (5, 60),              # 5 login attempts per minute per identity
    "AUTH.MFA": (10, 60),               # generic AUTH.MFA bucket (legacy alias)
    # Sensitive credential/recovery commands as actually registered in the
    # command registry (Audit S6 — these were previously uncovered; only the
    # nonexistent "AUTH.MFA" alias was listed). Keyed per-identity (IP for anon,
    # user_id for authed) by the /execute caller.
    "AUTH.FORGOT_PASSWORD": (5, 60),    # 5 reset requests per minute per identity
    "AUTH.RESET_PASSWORD": (5, 60),     # 5 reset completions per minute per identity
    "MFA.VERIFY": (10, 60),             # 10 MFA enable-verify attempts per minute
    "MFA.VALIDATE": (10, 60),           # 10 login MFA-code checks per minute
    "MFA.DISABLE": (10, 60),            # 10 MFA disable attempts per minute
    "LICENSE.VALIDATE": (10, 60),       # 10 validates per minute per org
    "LICENSE.ACTIVATE": (1, 60),        # 1 activation per minute per machine (via fingerprint)
    "PAYMENT.CHARGE": (1, 60),          # 1 charge per minute per org
    "EXPORT.USERS": (2, 60),            # 2 exports per minute per org
    "EXPORT.LICENSES": (2, 60),         # 2 exports per minute per org
}

_limits_lock = threading.Lock()


def register_command_limit(command: str, max_requests: int, window_seconds: int) -> None:
    """Register a per-command rate limit."""
    with _limits_lock:
        _command_limits[command] = (max_requests, window_seconds)


def get_command_limit(command: str) -> Optional[tuple[int, int]]:
    """Look up a command's rate limit, with wildcard matching.

    Examples:
        get_command_limit("AUTH.LOGIN") -> (5, 60)
        get_command_limit("AUTH.UNKNOWN") -> (5, 60) via "AUTH.*" wildcard
        get_command_limit("LICENSE.VALIDATE") -> (10, 60)
    """
    with _limits_lock:
        # Exact match
        if command in _command_limits:
            return _command_limits[command]

        # Wildcard match (e.g., "AUTH.*")
        parts = command.split(".")
        if len(parts) >= 2:
            category = parts[0]
            wildcard = f"{category}.*"
            if wildcard in _command_limits:
                return _command_limits[wildcard]

    return None


# ── Per-command user quota ────────────────────────────────────────────────────
# Maps "command:org_id" -> (max_requests, window_seconds) for org-wide overrides
_org_command_limits: dict[str, tuple[int, int]] = {}
_org_lock = threading.Lock()


def set_org_command_limit(org_id: str, command: str, max_requests: int, window_seconds: int) -> None:
    """Set an org-specific override for a command limit."""
    with _org_lock:
        _org_command_limits[f"{command}:{org_id}"] = (max_requests, window_seconds)


def get_org_command_limit(org_id: str, command: str) -> Optional[tuple[int, int]]:
    """Look up an org-specific command limit override."""
    with _org_lock:
        return _org_command_limits.get(f"{command}:{org_id}")


# ── Rate Limit Check ──────────────────────────────────────────────────────────

async def check_command_rate_limit(
    user_id: Optional[str],
    org_id: Optional[str],
    command: str,
) -> tuple[bool, int, float]:
    """Check if a user/org is allowed to execute a command.

    Args:
        user_id: User ID from JWT token (optional for anon)
        org_id: Organization ID from JWT or API key (optional)
        command: Command code (e.g., "LICENSE.VALIDATE")

    Returns:
        (allowed: bool, remaining: int, reset_at: float)
    """
    now = time.time()

    # Periodic cleanup
    global _last_cleanup
    if now - _last_cleanup > 120:
        _last_cleanup = now
        _counter.cleanup(now)

    # Look up the limit (org override > command default > None)
    limit = None
    if org_id:
        limit = get_org_command_limit(org_id, command)
    if limit is None:
        limit = get_command_limit(command)

    # No limit registered for this command — allow it
    if limit is None:
        return True, -1, now  # -1 remaining means "unlimited/unchecked"

    max_requests, window_seconds = limit

    # Build rate limit key: "cmd:<command>:<org_id>" or "cmd:<command>:<user_id>"
    # (org level for bulk operations, user level for account-specific).
    #
    # EXPORT.*/PAYMENT.* prefer an org-scoped key, but MUST still be limited when
    # no org context is present: the previous `return True` here let an anonymous
    # or org-less caller bypass the EXPORT/PAYMENT limit entirely. Fall back to the
    # user/IP identity (passed in as user_id by the /execute caller) so the limit
    # always applies. (Audit: command-rl org_id=None bypass)
    if command.startswith("EXPORT.") or command.startswith("PAYMENT."):
        scope = org_id or user_id
        if not scope:
            return True, -1, now  # No identity at all — nothing to key on
        limit_key = f"cmd:{command}:{scope}"
    else:
        # User-level limits for auth/license operations
        if not user_id:
            return True, -1, now  # No user context, allow
        limit_key = f"cmd:{command}:{user_id}"

    allowed, remaining, reset_at = _hit_shared(limit_key, now, window_seconds, max_requests)
    return allowed, remaining, reset_at
