"""SOC 2 CC6 — Admin MFA enforcement middleware.

When BASTION_ADMIN_REQUIRE_MFA=true, any request to /admin* paths or
/api/v1/admin* paths from an authenticated user without an active MFA
device is rejected with 403 MFA_REQUIRED.

Exempt paths: /admin/login, /api/v1/auth/*, /api/v1/oidc/*
"""

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from config import get_settings

logger = logging.getLogger("bastion.admin_mfa")

_ADMIN_PREFIXES = ("/admin", "/api/v1/admin")
_EXEMPT_PREFIXES = ("/api/v1/auth", "/api/v1/oidc", "/admin/login")


class AdminMfaMiddleware(BaseHTTPMiddleware):
    """Require active MFA for all admin-scoped endpoints."""

    async def dispatch(self, request: Request, call_next):
        s = get_settings()
        if not s.admin_require_mfa:
            return await call_next(request)

        path = request.url.path

        # Only enforce on admin paths
        if not any(path.startswith(p) for p in _ADMIN_PREFIXES):
            return await call_next(request)

        # Exempt auth/login paths
        if any(path.startswith(p) for p in _EXEMPT_PREFIXES):
            return await call_next(request)

        # Read user from request state (set by auth middleware)
        user = getattr(request.state, "user", None)
        if user is None:
            return await call_next(request)  # auth middleware handles 401

        # Check if user has an active MFA device
        has_mfa = await _user_has_active_mfa(request, user)
        if not has_mfa:
            logger.warning(
                "admin_mfa_blocked user_id=%s path=%s",
                getattr(user, "id", "?"),
                path,
            )
            return JSONResponse(
                status_code=403,
                content={
                    "ok": False,
                    "error": {
                        "code": "MFA_REQUIRED",
                        "message": (
                            "Admin access requires MFA. "
                            "Enroll a TOTP app or passkey at /account."
                        ),
                    },
                },
            )

        return await call_next(request)


async def _user_has_active_mfa(request: Request, user) -> bool:
    """Return True if the user has at least one active TOTP or WebAuthn credential."""
    try:
        from sqlalchemy import text

        # Try to get a DB session from the app state
        async_session = request.app.state.db_session_factory
        if async_session is None:
            # FAIL CLOSED (was fail-open). SOC 2 CC6 requires that an MFA gate
            # denies admin access when the gate cannot prove a second factor
            # exists. Missing db_session_factory is a deploy misconfig; refuse
            # the request rather than silently bypass MFA.
            logger.warning("admin_mfa: db_session_factory missing on app state — denying admin access")
            return False

        async with async_session() as db:
            # Check TOTP
            result = await db.execute(
                text("SELECT id FROM totp_credentials WHERE user_id=:uid AND enabled=1 LIMIT 1"),
                {"uid": user.id},
            )
            if result.fetchone():
                return True

            # Check WebAuthn
            result = await db.execute(
                text("SELECT id FROM webauthn_credentials WHERE user_id=:uid LIMIT 1"),
                {"uid": user.id},
            )
            if result.fetchone():
                return True

        return False
    except Exception as exc:
        # FAIL CLOSED (was fail-open). Transient DB errors MUST NOT silently
        # bypass admin-MFA enforcement. The operator-facing cost is a 503-ish
        # error on rare DB blips; the security cost of the prior behaviour
        # was "any DB flake opens every admin route". The former is fixable
        # via retry / DB healthcheck; the latter is a SOC 2 CC6 failure.
        logger.warning("admin_mfa check failed: %s — denying admin access (fail-closed)", exc)
        return False
