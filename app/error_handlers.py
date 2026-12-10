"""Centralized FastAPI exception handlers for Bastionary."""

import logging
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from utils.errors import BastionError, error_response

logger = logging.getLogger("bastion.errors")

def register_error_handlers(app):
    """Register sanitizing exception handlers on the FastAPI app."""

    @app.exception_handler(BastionError)
    async def bastion_error_handler(request: Request, exc: BastionError):
        return JSONResponse(
            status_code=exc.status,
            content=error_response("", exc.code, exc.message),
        )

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
            content={"detail": "Request validation failed", "errors": errors},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )
