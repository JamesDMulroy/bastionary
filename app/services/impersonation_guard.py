"""Middleware that restricts impersonation tokens to read-only and audits all actions."""

import logging

from database import async_session
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from utils.security import decode_token

from services.audit import log_command

logger = logging.getLogger("bastionary.impersonation")
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class ImpersonationGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        token_payload = self._extract_impersonation(request)
        if token_payload is None:
            return await call_next(request)

        admin_id = token_payload.get("impersonated_by", "unknown")
        target_id = token_payload.get("sub")

        # Block write operations under impersonation
        if request.method not in SAFE_METHODS:
            logger.warning("Impersonation write blocked: admin=%s target=%s %s %s",
                           admin_id, target_id, request.method, request.url.path)
            return Response(content='{"detail":"Write operations disabled during impersonation"}',
                            status_code=403, media_type="application/json")

        # Audit the read
        async with async_session() as db:
            await log_command(db, f"IMPERSONATE.{request.method}", "success",
                              user_id=target_id, params={"admin_id": admin_id, "path": request.url.path})
            await db.commit()

        response = await call_next(request)
        response.headers["X-Impersonated-By"] = admin_id
        return response

    @staticmethod
    def _extract_impersonation(request: Request) -> dict | None:
        auth = request.headers.get("authorization", "")
        if not auth.startswith("Bearer "):
            return None
        try:
            payload = decode_token(auth[7:])
            return payload if payload.get("impersonation") else None
        except Exception:
            return None
