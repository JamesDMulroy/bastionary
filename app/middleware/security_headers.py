"""Security headers middleware — adds standard security headers to all responses."""

import os

from hosted_csp import STRICT_CSP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

# Paths that serve Swagger/ReDoc UI and need relaxed CSP
_DOCS_PATHS = {"/docs", "/redoc", "/openapi.json"}

# CSP that allows Swagger UI's inline scripts and CDN resources
_DOCS_CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "font-src 'self' https://cdn.jsdelivr.net; "
    "object-src 'none'; frame-ancestors 'none'"
)

# Every HTML page Bastionary serves loads its scripts from /static (see
# hosted_csp.py and tests/auto/test_hosted_csp.py), so no page needs inline script.
_HTML_CSP = STRICT_CSP

# Strict CSP for API endpoints
_API_CSP = "default-src 'none'; frame-ancestors 'none'"

PERMISSIONS_POLICY = (
    "camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), hid=(), "
    "display-capture=(), "
    "publickey-credentials-create=(self), publickey-credentials-get=(self)"
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        ctype = response.headers.get("content-type", "")

        # Choose CSP: a route's own policy > docs UI > HTML pages > strict API default
        if "content-security-policy" in response.headers:
            pass
        elif path in _DOCS_PATHS:
            response.headers["Content-Security-Policy"] = _DOCS_CSP
        elif ctype.startswith("text/html"):
            response.headers["Content-Security-Policy"] = _HTML_CSP
        else:
            response.headers["Content-Security-Policy"] = _API_CSP

        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        # A route may set a stricter policy (token pages send no-referrer); keep it.
        if "referrer-policy" not in response.headers:
            response.headers["Referrer-Policy"] = "strict-origin"
        response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
        # Passkeys need publickey-credentials-*; nothing here uses the rest.
        if "permissions-policy" not in response.headers:
            response.headers["Permissions-Policy"] = PERMISSIONS_POLICY

        # HSTS enabled by default in production (opt-out via DISABLE_HSTS=true)
        if os.getenv("DISABLE_HSTS", "false").lower() != "true":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        return response
