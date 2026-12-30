"""In-memory sliding window rate limiter middleware for FastAPI.

Provides four layers of rate limiting:
1. Per-endpoint — applied via @rate_limit decorator on specific routes
2. Per-IP (anonymous fallback: 60 req/hr, BASTION_RATE_LIMIT_ANONYMOUS_PER_HOUR)
3. Per-user with license tier support:
   - signed in:  3,600 req/hr (BASTION_RATE_LIMIT_USER_PER_HOUR)
   - pro:        1,000 req/hr
   - enterprise: unlimited
   - admin:      unlimited

Returns 429 with Retry-After header when limits are exceeded.
All responses include X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset headers.
Enterprise/admin tier responses include X-RateLimit-Tier: unlimited.
"""

import logging
import threading
import time
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from utils.client_ip import get_client_ip
from utils.security import decode_token

logger = logging.getLogger("bastion.rate_limiter")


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
                # Denied -- find when the oldest relevant entry expires
                reset_at = timestamps[0] + window_seconds
                remaining = 0
                return False, remaining, reset_at

            timestamps.append(now)
            remaining = max_requests - len(timestamps)
            reset_at = now + window_seconds
            return True, remaining, reset_at

    def cleanup(self, now: float, max_age: int = 3700):
        """Remove keys with no recent timestamps. Call periodically.

        max_age bumped to 3700s (slightly over 1hr) to cover hourly windows.
        """
        cutoff = now - max_age
        with self._lock:
            dead_keys = [k for k, v in self._windows.items() if not v or v[-1] < cutoff]
            for k in dead_keys:
                del self._windows[k]


# Singleton storage
_counter = SlidingWindowCounter()
_last_cleanup = 0.0

# ── IP Blocklist / Allowlist ──────────────────────────────────────────────────
_ip_blocklist: set[str] = set()
_ip_allowlist: set[str] = set()
_ip_list_lock = threading.Lock()

def block_ip(ip: str) -> None:
    with _ip_list_lock:
        _ip_blocklist.add(ip)

def unblock_ip(ip: str) -> None:
    with _ip_list_lock:
        _ip_blocklist.discard(ip)

def allowlist_ip(ip: str) -> None:
    with _ip_list_lock:
        _ip_allowlist.add(ip)

def is_ip_blocked(ip: str) -> bool:
    with _ip_list_lock:
        return ip in _ip_blocklist

def is_ip_allowed(ip: str) -> bool:
    with _ip_list_lock:
        return ip in _ip_allowlist

def get_blocked_ips() -> list[str]:
    with _ip_list_lock:
        return sorted(_ip_blocklist)


# ── License tier cache ────────────────────────────────────────────────────────
# Maps user_id -> (tier, cached_at)
# TTL = 300s so a tier change takes effect within 5 minutes
_tier_cache: dict[str, tuple[str, float]] = {}
_tier_cache_lock = threading.Lock()
_TIER_CACHE_TTL = 300.0


def _get_cached_tier(user_id: str, now: float) -> str | None:
    with _tier_cache_lock:
        entry = _tier_cache.get(user_id)
        if entry and (now - entry[1]) < _TIER_CACHE_TTL:
            return entry[0]
    return None


def _set_cached_tier(user_id: str, tier: str, now: float) -> None:
    with _tier_cache_lock:
        _tier_cache[user_id] = (tier, now)


# ── Endpoint limit registry (populated by @rate_limit decorator) ─────────────

# Maps "METHOD /path" -> (max_requests, window_seconds)
_endpoint_limits: dict[str, tuple[int, int]] = {}


def register_endpoint_limit(method: str, path: str, max_requests: int, window_seconds: int):
    """Register a per-endpoint rate limit. Called by the @rate_limit decorator."""
    key = f"{method.upper()} {path}"
    _endpoint_limits[key] = (max_requests, window_seconds)


def get_endpoint_limit(method: str, path: str) -> tuple[int, int] | None:
    """Look up endpoint-specific limit, returns (max_requests, window_seconds) or None."""
    return _endpoint_limits.get(f"{method.upper()} {path}")


# ── Default limits (anonymous / unauthenticated fallback) ─────────────────────

IP_RATE_LIMIT = 60         # requests per window (anonymous)
IP_RATE_WINDOW = 3600      # 1 hour

# Paths exempt from rate limiting
EXEMPT_PATHS = {"/", "/docs", "/redoc", "/openapi.json", "/health"}



# ── Per-tenant rate limit config ─────────────────────────────────────────────
# Maps tenant_id -> (max_requests, window_seconds). Overrides tier defaults.
# Set via admin API: POST /admin/tenants/{id}/rate-limit
_tenant_limits: dict[str, tuple[int, int]] = {}
_tenant_lock = threading.Lock()


def set_tenant_rate_limit(tenant_id: str, max_requests: int, window_seconds: int) -> None:
    with _tenant_lock:
        _tenant_limits[tenant_id] = (max_requests, window_seconds)


def clear_tenant_rate_limit(tenant_id: str) -> None:
    with _tenant_lock:
        _tenant_limits.pop(tenant_id, None)


def get_tenant_rate_limit(tenant_id: str) -> tuple[int, int] | None:
    with _tenant_lock:
        return _tenant_limits.get(tenant_id)


def _extract_tenant_id(request: Request) -> str | None:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth[7:]
    try:
        payload = decode_token(token)
        if payload:
            return payload.get("org_id") or payload.get("tenant_id")
    except Exception:
        logger.debug("ignored error", exc_info=True)
    return None

# ── Middleware ────────────────────────────────────────────────────────────────

class _RouteLimitGate(BaseHTTPMiddleware):
    """Run the current request's limiter at a leaf's pre-handler boundary.

    FastAPI 0.137 shares leaf routes between includes and even applications.
    Resolve the limiter from scope so wrapping a shared route cannot bind it to
    another application or impose limits on an app without this middleware.
    """

    async def dispatch(self, request: Request, call_next):
        dispatch = request.scope.get("bastion.rate_limit_dispatch")
        if dispatch is None:
            return await call_next(request)
        return await dispatch(request, call_next)


def _install_route_gates(router, seen=None):
    """Cover flat (0.136) and lazy included (0.137) router trees."""
    if seen is None:
        seen = set()
    if id(router) in seen:
        return
    seen.add(id(router))
    for route in router.routes:
        included = getattr(route, "original_router", None)
        if included is not None:
            # _IncludedRouter.handle runs BEFORE scope["route"] is selected.
            _install_route_gates(included, seen)
        elif not isinstance(route.handle, _RouteLimitGate):
            route.handle = _RouteLimitGate(route.handle)
    if not isinstance(router.default, _RouteLimitGate):
        router.default = _RouteLimitGate(router.default)


def _matched_route_path(request: Request) -> str | None:
    route = request.scope.get("route")
    if not isinstance(route, APIRoute) or request.method not in route.methods:
        return None
    # 0.137 retains the original APIRoute.path (without include prefixes).
    # Only its routing-generated context supplies the effective template.
    context = request.scope.get("fastapi", {}).get("effective_route_context")
    if context is not None and context.original_route is route:
        return context.path
    return route.path


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Applies per-IP, per-user (tier-aware), and per-endpoint sliding window rate limits."""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        # Repeat this idempotent walk to cover routes added to lazy included
        # routers after startup. Installation has no await and never patches a
        # framework class; shared leaf instances are wrapped only once.
        _install_route_gates(request.app.router)
        request.scope["bastion.rate_limit_dispatch"] = self._dispatch_at_route
        request.scope["bastion.rate_limit_checked"] = False
        request.scope.pop("bastion.rate_limit_headers", None)
        response = await call_next(request)
        if request.scope["bastion.rate_limit_checked"]:
            # Exception handlers can construct a response outside the leaf gate.
            response.headers.update(request.scope.get("bastion.rate_limit_headers", {}))
            return response

        # Slash redirects do not enter a route's handle or the router default.
        async def routing_response(_request):
            return response

        return await self._dispatch_limits(request, routing_response)

    async def _dispatch_at_route(self, request: Request, call_next):
        if request.scope["bastion.rate_limit_checked"]:
            return await call_next(request)
        request.scope["bastion.rate_limit_checked"] = True
        return await self._dispatch_limits(request, call_next)

    async def _dispatch_limits(self, request: Request, call_next):
        path = request.url.path
        if path in EXEMPT_PATHS:
            return await call_next(request)

        now = time.time()
        method = request.method

        # HTML page navigations (GET of any non-API route — hosted login/forgot/
        # reset, admin pages, static assets) are NOT charged against the anonymous
        # API bucket. Otherwise a shared-NAT user, a page refresh, or navigating
        # login -> forgot -> reset trips the 60 req/hr anon limit and gets served a
        # raw JSON RATE_LIMITED error instead of the page. The command bus
        # (POST /api/v1/execute), all other /api/* routes, and per-endpoint limits
        # still apply, so abuse vectors remain covered. (Audit NXT-22)
        if method == "GET" and not path.startswith("/api"):
            return await call_next(request)
        ip = get_client_ip(request, default="127.0.0.1")

        # Periodic cleanup (every 120s)
        global _last_cleanup
        if now - _last_cleanup > 120:
            _last_cleanup = now
            _counter.cleanup(now)

        # ── 1. Per-endpoint limit (most specific, checked first) ──────────
        route_path = _matched_route_path(request)
        ep_limit = get_endpoint_limit(method, route_path) if route_path is not None else None
        if ep_limit:
            ep_max, ep_window = ep_limit
            ep_key = f"ep:{ip}:{method}:{route_path}"
            allowed, remaining, reset_at = _counter.hit(ep_key, now, ep_window, ep_max)
            if not allowed:
                return _rate_limited_response(ep_max, remaining, reset_at, now)

        # ── 2. Identify user + license tier ───────────────────────────────
        user_id = _extract_user_id(request)
        tier = None
        if user_id:
            tier = _get_cached_tier(user_id, now)
            if tier is None:
                tier = await _lookup_user_tier(user_id)
                _set_cached_tier(user_id, tier, now)

        # ── 3. Apply tier-based limit ─────────────────────────────────────
        from services.access_control import get_rate_limit_for_tier

        tier_max, tier_window = get_rate_limit_for_tier(tier)

        # Unlimited tiers (enterprise, admin) -- skip enforcement
        if tier_max == 0:
            headers = {
                "X-RateLimit-Limit": "unlimited",
                "X-RateLimit-Remaining": "unlimited",
                "X-RateLimit-Tier": tier or "unknown",
            }
            request.scope["bastion.rate_limit_headers"] = headers
            response = await call_next(request)
            response.headers.update(headers)
            return response

        # Use user-scoped key if authenticated, IP-scoped otherwise
        if user_id:
            limit_key = f"tier:{user_id}"
        else:
            limit_key = f"ip:{ip}"

        allowed, remaining, reset_at = _counter.hit(limit_key, now, tier_window, tier_max)
        if not allowed:
            return _rate_limited_response(tier_max, remaining, reset_at, now, tier=tier)

        # ── 4. Per-tenant rate limiting ───────────────────────────────────
        tenant_id = _extract_tenant_id(request)
        if tenant_id:
            tenant_cfg = get_tenant_rate_limit(tenant_id)
            if tenant_cfg:
                t_max, t_window = tenant_cfg
                t_key = f"tenant:{tenant_id}"
                t_ok, t_rem, t_rst = _counter.hit(t_key, now, t_window, t_max)
                if not t_ok:
                    resp = _rate_limited_response(t_max, t_rem, t_rst, now)
                    resp.headers["X-RateLimit-Scope"] = "tenant"
                    return resp

        # ── Proceed ──────────────────────────────────────────────────────
        headers = {
            "X-RateLimit-Limit": str(tier_max),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(int(reset_at)),
        }
        if tier:
            headers["X-RateLimit-Tier"] = tier
        request.scope["bastion.rate_limit_headers"] = headers
        response = await call_next(request)
        response.headers.update(headers)
        return response


def _extract_user_id(request: Request) -> str | None:
    """Try to extract user ID from the Authorization header JWT."""
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return None
    try:
        payload = decode_token(auth[7:])
        if payload.get("type") == "access":
            return str(payload["sub"])
    except Exception:
        logger.debug("ignored error", exc_info=True)
    return None


async def _lookup_user_tier(user_id: str) -> str:
    """Query the DB for the user's highest active license tier.

    Returns the best tier found, or 'free' for authenticated users with no license.
    """
    try:
        from database import async_session
        from models.license import License
        from models.user import User
        from sqlalchemy import select

        async with async_session() as db:
            # Check superadmin
            user_result = await db.execute(
                select(User.is_superadmin).where(User.id == user_id)
            )
            row = user_result.first()
            if row and row[0]:
                return "admin"

            # Find highest active license tier
            result = await db.execute(
                select(License.tier).where(
                    License.user_id == user_id,
                    License.status == "active",
                )
            )
            tiers = [r[0] for r in result.all()]

            if not tiers:
                return "free"

            # Rank: enterprise > pro > free/standard
            tier_rank = {"enterprise": 3, "pro": 2, "free": 1, "standard": 1}
            best = max(tiers, key=lambda t: tier_rank.get(t, 0))
            # Normalize "standard" -> "free" for rate limit lookup
            if best == "standard":
                return "free"
            return best

    except Exception:
        logger.exception("tier_lookup_failed user_id=%s", user_id)
        return "free"


def _rate_limited_response(
    limit: int,
    remaining: int,
    reset_at: float,
    now: float,
    tier: str | None = None,
) -> JSONResponse:
    """Build a 429 response with standard rate limit headers."""
    retry_after = max(1, int(reset_at - now))
    headers = {
        "Retry-After": str(retry_after),
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(int(reset_at)),
    }
    if tier:
        headers["X-RateLimit-Tier"] = tier

    return JSONResponse(
        status_code=429,
        content={
            "ok": False,
            "command": "",
            "error": {
                "code": "RATE_LIMITED",
                "message": f"Rate limit exceeded ({limit} requests per hour). Try again later.",
            },
        },
        headers=headers,
    )
