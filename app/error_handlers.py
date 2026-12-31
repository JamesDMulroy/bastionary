"""Centralized FastAPI exception handlers for Bastionary."""

import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from utils.errors import BastionError, error_response
from utils.request_id import current_request_id

logger = logging.getLogger("bastion.errors")


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "security_request_id", None) or current_request_id()


def register_error_handlers(app):
    """Register sanitizing exception handlers on the FastAPI app."""

    @app.exception_handler(BastionError)
    async def bastion_error_handler(request: Request, exc: BastionError):
        content = error_response("", exc.code, exc.message)
        if rid := _request_id(request):
            content["error"]["request_id"] = rid
        return JSONResponse(status_code=exc.status, content=content)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        # Sanitized: field locations + error types only. Never echo the submitted input values (exc.errors() entries carry an 'input' key).
        errors = [
            {
                "field": ".".join(str(p) for p in err.get("loc", [])),
                "error": err.get("type", "invalid"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={"detail": "Request validation failed", "errors": errors, "request_id": _request_id(request)},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        rid = _request_id(request)
        logger.error("Unhandled exception request_id=%s: %s", rid, exc, exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "request_id": rid},
        )
