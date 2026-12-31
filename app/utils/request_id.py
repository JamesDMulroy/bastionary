"""The id the security-audit middleware gives each HTTP request.

It is sent back in the X-Security-Request-ID header, in error bodies and in
every log line, so one id ties a user's error report to the server's logs.
"""

import logging

from services.security_audit import current_security_scope


def current_request_id() -> str | None:
    scope = current_security_scope.get() or {}
    return (scope.get("state") or {}).get("security_request_id")


class RequestIdFilter(logging.Filter):
    """Adds ``record.request_id`` ("-" outside a request)."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = current_request_id() or "-"
        return True
