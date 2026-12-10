"""Rate limiting service with per-IP token buckets, endpoint groups, and brute-force protection."""

from dataclasses import dataclass, field
import asyncio
import time

from fastapi import HTTPException
from starlette.requests import Request

from utils.client_ip import get_client_ip


@dataclass
class TokenBucket:
    limit: int
    period: float  # seconds
    tokens: float = 0.0
    last_refill: float = field(default_factory=time.time)

    def consume(self) -> bool:
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.limit, self.tokens + elapsed * (self.limit / self.period))
        self.last_refill = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False

    @property
    def retry_after(self) -> int:
        if self.tokens >= 1.0:
            return 0
        return max(1, int((1.0 - self.tokens) * self.period / self.limit))


# Endpoint group configs: (max_requests, period_seconds)
RATE_LIMITS: dict[str, tuple[int, int]] = {
    "auth": (5, 60),
    "api": (60, 60),
    "default": (30, 60),
}

# IP whitelist — these IPs bypass rate limiting
_ip_whitelist: set[str] = {"127.0.0.1", "::1"}

# Per-IP buckets: {ip: {group: TokenBucket}}
_buckets: dict[str, dict[str, TokenBucket]] = {}
_buckets_lock = asyncio.Lock()

# Failed login tracking: {ip: [timestamps]}
_failed_logins: dict[str, list[float]] = {}
# Blocked IPs with expiry: {ip: blocked_until_timestamp}
_blocked_ips: dict[str, float] = {}
_login_lock = asyncio.Lock()

FAILED_LOGIN_THRESHOLD = 10
FAILED_LOGIN_WINDOW = 900  # 15 minutes
BLOCK_DURATION = 900  # 15 minutes


def add_to_whitelist(ip: str) -> None:
    _ip_whitelist.add(ip)


def remove_from_whitelist(ip: str) -> None:
    _ip_whitelist.discard(ip)


def _get_endpoint_group(path: str) -> str:
    if "/auth" in path or "/login" in path:
        return "auth"
    elif "/api/" in path:
        return "api"
    return "default"


def _get_bucket(ip: str, group: str) -> TokenBucket:
    if ip not in _buckets:
        _buckets[ip] = {}
    if group not in _buckets[ip]:
        limit, period = RATE_LIMITS.get(group, RATE_LIMITS["default"])
        _buckets[ip][group] = TokenBucket(limit=limit, period=period, tokens=limit)
    return _buckets[ip][group]


async def check_rate_limit(request: Request) -> None:
    """FastAPI dependency: raises HTTP 429 if rate limit exceeded."""
    ip = get_client_ip(request)

    if ip in _ip_whitelist:
        return

    # Check if IP is blocked from brute-force
    blocked_until = _blocked_ips.get(ip)
    if blocked_until is not None:
        now = time.time()
        if now < blocked_until:
            retry_after = max(1, int(blocked_until - now))
            raise HTTPException(
                status_code=429,
                detail="IP temporarily blocked due to repeated failed attempts",
                headers={"Retry-After": str(retry_after)},
            )
        else:
            # Block expired, clean up
            _blocked_ips.pop(ip, None)
            _failed_logins.pop(ip, None)

    group = _get_endpoint_group(request.url.path)

    async with _buckets_lock:
        bucket = _get_bucket(ip, group)
        if not bucket.consume():
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(bucket.retry_after)},
            )


async def track_failed_login(ip: str) -> None:
    """Call after a failed login attempt. Auto-blocks IP after threshold."""
    async with _login_lock:
        now = time.time()
        cutoff = now - FAILED_LOGIN_WINDOW

        if ip not in _failed_logins:
            _failed_logins[ip] = []

        # Prune old entries
        _failed_logins[ip] = [t for t in _failed_logins[ip] if t > cutoff]
        _failed_logins[ip].append(now)

        if len(_failed_logins[ip]) >= FAILED_LOGIN_THRESHOLD:
            _blocked_ips[ip] = now + BLOCK_DURATION


async def clear_failed_logins(ip: str) -> None:
    """Call after successful login to reset failed attempts."""
    async with _login_lock:
        _failed_logins.pop(ip, None)
        _blocked_ips.pop(ip, None)


def get_rate_limit_status(ip: str) -> dict:
    """Get current rate limit status for an IP."""
    if ip in _ip_whitelist:
        return {"whitelisted": True}
    blocked_until = _blocked_ips.get(ip)
    if blocked_until is not None and time.time() < blocked_until:
        return {"blocked": True, "blocked_until": blocked_until}
    status = {}
    for group, bucket in _buckets.get(ip, {}).items():
        status[group] = {"tokens": round(bucket.tokens, 1), "limit": bucket.limit, "period": bucket.period}
    return status
