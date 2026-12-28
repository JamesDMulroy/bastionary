"""Decorator for applying per-endpoint rate limits.

Usage:
    from utils.rate_limit_decorator import rate_limit

    @router.post("/expensive-operation")
    @rate_limit(requests=10, window=60)
    async def expensive_operation():
        ...

The decorator registers the endpoint's rate limit in the middleware registry.
The actual enforcement happens in RateLimitMiddleware — the decorator just
records the limit configuration at import time.
"""

import functools
from collections.abc import Callable

from middleware.rate_limiter import register_endpoint_limit


def rate_limit(requests: int = 10, window: int = 60, methods: list[str] | None = None):
    """Decorator to set a per-endpoint rate limit.

    Args:
        requests: Maximum number of requests allowed within the window.
        window: Time window in seconds.
        methods: HTTP methods to apply to (default: all common methods).
    """
    if methods is None:
        methods = ["GET", "POST", "PUT", "PATCH", "DELETE"]

    def decorator(func: Callable) -> Callable:
        # Extract the route path from FastAPI's route registration.
        # We store the config on the function; the middleware picks it up
        # when the app starts via route introspection in the startup hook.
        func._rate_limit_requests = requests
        func._rate_limit_window = window
        func._rate_limit_methods = methods

        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            return await func(*args, **kwargs)

        # Copy rate limit attrs to wrapper
        wrapper._rate_limit_requests = requests
        wrapper._rate_limit_window = window
        wrapper._rate_limit_methods = methods

        return wrapper

    return decorator


def register_decorated_routes(app):
    """Scan all registered routes and register rate limits for decorated endpoints.

    Call this during app startup (lifespan) after all routers are included.
    """
    for route in app.routes:
        _register_route_limit(route)


def _register_route_limit(route):
    """Register the limit for one route entry, recursing into included routers.

    Newer FastAPI stores each include_router() call as a wrapper entry that
    resolves its prefix-joined routes lazily via effective_candidates(); the
    resolved contexts expose the final path plus the original endpoint, so
    decorated endpoints register under their effective paths. Older versions
    list flat APIRoute objects, which the same endpoint/path handling covers.
    """
    for resolver in ("effective_route_contexts", "effective_candidates"):
        effective = getattr(route, resolver, None)
        if callable(effective):
            for candidate in effective():
                # A candidate may wrap the resolved context (final path,
                # endpoint and methods) instead of exposing them itself.
                _register_route_limit(getattr(candidate, "context", None) or candidate)
            return

    endpoint = getattr(route, "endpoint", None)
    if endpoint is None:
        return

    max_req = getattr(endpoint, "_rate_limit_requests", None)
    if max_req is None:
        return

    window = getattr(endpoint, "_rate_limit_window", 60)
    route_methods = getattr(endpoint, "_rate_limit_methods", None)
    path = getattr(route, "path", None)

    if not path:
        return

    # Get methods from the route itself if the decorator didn't specify
    if route_methods is None:
        route_methods = getattr(route, "methods", {"GET"})

    for method in route_methods:
        register_endpoint_limit(method.upper(), path, max_req, window)
