"""Rate limiting middleware.

Two layers:

1. The legacy slowapi-driven per-IP / per-command bucket (kept untouched so
   existing decorators on routes continue to work).
2. Tenant-scoped + per-user sliding-window buckets backed by Redis when
   ``BASTION_REDIS_URL`` is set, with an in-memory fallback otherwise. Quotas
   come from the tenant's Bastionary plan tier (free/pro/enterprise) and can
   be overridden per tenant via :func:`set_tenant_override`.

Implements [PLANNED] Tenant-scoped rate limits.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from typing import Any

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request
from starlette.responses import JSONResponse


# ── Layer 1: legacy slowapi command bucket (unchanged) ──────────────────────
RATE_LIMITS = {
    "AUTH.LOGIN": "5/minute",
    "AUTH.REGISTER": "3/hour",
    "LICENSE.VALIDATE": "60/minute",
}

DEFAULT_LIMIT = "30/minute"

limiter = Limiter(key_func=get_remote_address)


def get_rate_limit(command: str) -> str:
    """Return the rate limit string for a given command code."""
    if command in RATE_LIMITS:
        return RATE_LIMITS[command]
    # Check prefix matches
    for prefix, limit in RATE_LIMITS.items():
        if command.startswith(prefix.split(".")[0] + "."):
            continue  # Only exact matches, not prefix
    return DEFAULT_LIMIT


async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "ok": False,
            "command": "",
            "error": {
                "code": "RATE_LIMITED",
                "message": "Too many requests. Try again later.",
            },
        },
    )


# ── Layer 2: tenant-scoped sliding-window quota ─────────────────────────────

# Tier defaults: (requests, window_seconds). Sized so the free tier still
# matches the slowapi 30/minute baseline.
TIER_DEFAULTS: dict[str, tuple[int, float]] = {
    "free": (30, 60.0),
    "pro": (300, 60.0),
    "enterprise": (3000, 60.0),
}

PER_USER_FRACTION = 0.5  # a single user may not consume more than this share

# tenant_id -> (limit, window_s) override
_tenant_overrides: dict[str, tuple[int, float]] = {}

# in-memory sliding window: key -> deque[timestamp]
_buckets: dict[str, deque[float]] = defaultdict(deque)


def set_tenant_override(tenant_id: str, *, limit: int, window_s: float = 60.0) -> None:
    if limit <= 0 or window_s <= 0:
        raise ValueError("limit and window_s must be positive")
    _tenant_overrides[tenant_id] = (limit, window_s)


def clear_tenant_override(tenant_id: str) -> None:
    _tenant_overrides.pop(tenant_id, None)


def quota_for(tenant_id: str, tier: str = "free") -> tuple[int, float]:
    if tenant_id in _tenant_overrides:
        return _tenant_overrides[tenant_id]
    return TIER_DEFAULTS.get(tier, TIER_DEFAULTS["free"])


def _redis_client():  # pragma: no cover — exercised only when Redis is up
    url = os.environ.get("BASTION_REDIS_URL")
    if not url:
        return None
    try:
        import redis  # type: ignore[import-not-found]
    except Exception:
        return None
    try:
        return redis.Redis.from_url(url, socket_timeout=0.5, socket_connect_timeout=0.5)
    except Exception:
        return None


def _check_in_memory(key: str, limit: int, window_s: float, *, now: float) -> tuple[bool, int]:
    bucket = _buckets[key]
    cutoff = now - window_s
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= limit:
        return False, 0
    bucket.append(now)
    return True, max(0, limit - len(bucket))


def _check_redis(client: Any, key: str, limit: int, window_s: float, *, now: float) -> tuple[bool, int]:  # pragma: no cover
    redis_key = f"bastionary:rl:{key}"
    pipe = client.pipeline()
    pipe.zremrangebyscore(redis_key, 0, now - window_s)
    pipe.zcard(redis_key)
    _, count = pipe.execute()
    if count >= limit:
        return False, 0
    pipe = client.pipeline()
    pipe.zadd(redis_key, {str(now): now})
    pipe.expire(redis_key, int(window_s) + 5)
    pipe.execute()
    return True, max(0, limit - count - 1)


def check_tenant_quota(
    tenant_id: str,
    *,
    user_id: str | None = None,
    tier: str = "free",
    cost: int = 1,
) -> dict[str, Any]:
    """Sliding-window check against the tenant + per-user buckets.

    Returns ``{"allowed": bool, "remaining": int, "limit": int, "window_s": float, "scope": str}``.
    The first scope to exhaust short-circuits the result.
    """
    if cost <= 0:
        raise ValueError("cost must be positive")
    now = time.time()
    limit, window_s = quota_for(tenant_id, tier)
    user_limit = max(1, int(limit * PER_USER_FRACTION))

    client = _redis_client()
    checker = (lambda k, lim, w: _check_redis(client, k, lim, w, now=now)) if client else (
        lambda k, lim, w: _check_in_memory(k, lim, w, now=now)
    )

    for _ in range(cost):
        ok, _remaining = checker(f"tenant:{tenant_id}", limit, window_s)
        if not ok:
            return {
                "allowed": False,
                "remaining": 0,
                "limit": limit,
                "window_s": window_s,
                "scope": "tenant",
            }
        if user_id:
            ok_u, _ru = checker(f"tenant:{tenant_id}:user:{user_id}", user_limit, window_s)
            if not ok_u:
                return {
                    "allowed": False,
                    "remaining": 0,
                    "limit": user_limit,
                    "window_s": window_s,
                    "scope": "user",
                }

    # Re-derive the conservative remaining from the in-memory bucket so the
    # response carries a useful number even with Redis (where counts are
    # eventually-consistent across pipeline calls).
    bucket = _buckets.get(f"tenant:{tenant_id}")
    cutoff = now - window_s
    used = 0
    if bucket is not None:
        used = sum(1 for ts in bucket if ts >= cutoff)
    return {
        "allowed": True,
        "remaining": max(0, limit - used),
        "limit": limit,
        "window_s": window_s,
        "scope": "tenant",
    }


def reset_for_tests() -> None:
    _buckets.clear()
    _tenant_overrides.clear()
