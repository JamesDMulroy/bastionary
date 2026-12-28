

import logging

from fastapi.responses import JSONResponse

_log = logging.getLogger("bastionary.errors")


class BastionError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


class NotFoundError(BastionError):
    def __init__(self, resource: str, identifier: str = ""):
        detail = f"{resource} not found" + (f": {identifier}" if identifier else "")
        super().__init__("NOT_FOUND", detail, 404)


class AuthError(BastionError):
    def __init__(self, message: str = "Authentication required"):
        super().__init__("AUTH_ERROR", message, 401)


# Alias used by several service modules
AuthenticationError = AuthError


class ForbiddenError(BastionError):
    def __init__(self, message: str = "Permission denied"):
        super().__init__("FORBIDDEN", message, 403)


class ConflictError(BastionError):
    def __init__(self, message: str):
        super().__init__("CONFLICT", message, 409)


class ValidationError(BastionError):
    def __init__(self, message: str):
        super().__init__("VALIDATION_ERROR", message, 422)


def error_response(command: str, code: str, message: str) -> dict:
    # covers: BAS-036
    from services.refusal_monitor import report_refusal
    report_refusal(command, code)
    return {"ok": False, "command": command, "error": {"code": code, "message": message}}


def success_response(command: str, data: dict | list | None = None) -> dict:
    return {"ok": True, "command": command, "data": data}


def api_error(command: str, e: BastionError) -> JSONResponse:
    return JSONResponse(status_code=e.status, content=error_response(command, e.code, e.message))


def internal_message(command: str, exc: BaseException, message: str = "An internal error occurred") -> str:
    """Log an unexpected failure and return a fixed message for the client.

    The exception text stays in the server log: it can carry SQL, paths or
    upstream responses that a caller has no business seeing.
    """
    _log.error("%s failed", command, exc_info=(type(exc), exc, exc.__traceback__))
    return message


_PUBLIC_MAX = 300


def public_message(exc: BaseException, fallback: str = "Invalid request") -> str:
    """Return the message a validation error was raised with, or a fallback.

    Only a short single-line message that the code itself raised is passed
    through; anything that looks like a rendered traceback is replaced.
    """
    args = getattr(exc, "args", ())
    msg = args[0] if args and isinstance(args[0], str) else ""
    if not msg or len(msg) > _PUBLIC_MAX or chr(10) in msg or "Traceback" in msg:
        return fallback
    return msg
