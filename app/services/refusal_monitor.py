"""Privacy-safe signals for refusals constructed by ``error_response``."""
# covers: BAS-036
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("bastion.refusal")

_SAFE_REASON_CODES = frozenset({
    "AUTH_ERROR", "FORBIDDEN", "NOT_FOUND", "CONFLICT", "VALIDATION_ERROR",
    "RATE_LIMITED", "CAPTCHA_FAILED", "REGISTRATION_DISABLED", "UNKNOWN_COMMAND",
    "IMPERSONATION_FORBIDDEN", "INTERNAL_ERROR", "INVALID_TOKEN", "EXPIRED_TOKEN",
    "INVALID_REFRESH_TOKEN", "AUTHORIZATION_PENDING", "SLOW_DOWN", "ACCESS_DENIED",
    "INVALID_DEVICE_CODE", "INVALID_GRANT",
})


def _safe_command(command: Any) -> str:
    # covers: BAS-036
    if not isinstance(command, str):
        return "UNKNOWN"
    try:
        # Import lazily: command registration imports service and error modules.
        from commands.registry import registry
    except ImportError:
        return "UNKNOWN"
    registered = registry.get(command)
    return registered.code if registered is not None else "UNKNOWN"


def _safe_reason(reason_code: Any) -> str:
    # covers: BAS-036
    return reason_code if isinstance(reason_code, str) and reason_code in _SAFE_REASON_CODES else "REFUSED"


def report_refusal(command: Any, reason_code: Any, *, monitor_source: Any = "error_response") -> None:
    # covers: BAS-036
    """Log and, in HTTP context, queue a safe declared-refusal audit signal."""
    safe_command = _safe_command(command)
    safe_reason = _safe_reason(reason_code)
    safe_source = monitor_source if isinstance(monitor_source, str) and monitor_source in ("error_response", "device_token") else "declared_refusal"
    timestamp = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    request_id = None
    try:
        from services.security_audit import current_security_scope
    except ImportError:
        current_security_scope = None
    scope = current_security_scope.get() if current_security_scope is not None else None
    if isinstance(scope, dict) and scope.get("type") == "http":
        state = scope.setdefault("state", {})
        raw_request_id = state.get("security_request_id")
        try:
            request_id = str(uuid.UUID(str(raw_request_id)))
        except (ValueError, TypeError, AttributeError):
            request_id = None
        pending = state.setdefault("pending_refusals", [])
        pending.append({"command": safe_command, "reason_code": safe_reason, "monitor_source": safe_source})
    logger.warning(json.dumps({
        "timestamp": timestamp,
        "event_kind": "api.refusal.reported",
        "command": safe_command,
        "reason_code": safe_reason,
        "monitor_source": safe_source,
        "request_id": request_id,
    }, separators=(",", ":"), sort_keys=True))
