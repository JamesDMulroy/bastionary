"""Pushed Authorization Requests (PAR) — RFC 9126.

Clients POST authorization parameters to /oauth/par and receive a short-lived
request_uri. The request_uri is then passed to the authorize endpoint instead
of the full parameter set.

Storage: in-memory dict (with TTL) for simplicity; Redis-ready via pluggable backend.
"""

import hashlib
import logging
import secrets
import time
from typing import Any

logger = logging.getLogger("bastion.par")

# In-memory store: {request_uri: {"params": {...}, "expires_at": float, "client_id": str}}
_PAR_STORE: dict[str, dict] = {}

# PAR requests expire after 90 seconds (RFC 9126 §2.1 recommends ≤600s)
PAR_TTL_SECONDS = 90
PAR_URI_PREFIX = "urn:ietf:params:oauth:request_uri:"


def _purge_expired() -> None:
    now = time.time()
    expired = [k for k, v in _PAR_STORE.items() if v["expires_at"] < now]
    for k in expired:
        del _PAR_STORE[k]


def create_par_request(
    client_id: str,
    params: dict[str, Any],
    require_pkce: bool = True,
) -> dict:
    """Store authorization request parameters and return a request_uri.

    Args:
        client_id: The OAuth client identifier.
        params: All authorization parameters (response_type, redirect_uri, scope, etc.)
        require_pkce: If True, reject requests without code_challenge.

    Returns:
        {"request_uri": "urn:...", "expires_in": 90}
    """
    _purge_expired()

    if require_pkce and not params.get("code_challenge"):
        from utils.errors import ValidationError
        raise ValidationError("PAR requests must include PKCE code_challenge")

    if not params.get("response_type"):
        from utils.errors import ValidationError
        raise ValidationError("response_type is required")

    raw = secrets.token_bytes(32)
    request_id = hashlib.sha256(raw).hexdigest()
    request_uri = f"{PAR_URI_PREFIX}{request_id}"

    _PAR_STORE[request_uri] = {
        "params": {**params, "client_id": client_id},
        "client_id": client_id,
        "expires_at": time.time() + PAR_TTL_SECONDS,
    }

    logger.info("par.created client_id=%s request_uri=%s", client_id, request_uri[:50])

    return {
        "request_uri": request_uri,
        "expires_in": PAR_TTL_SECONDS,
    }


def retrieve_par_request(request_uri: str) -> dict[str, Any]:
    """Retrieve and consume a PAR request.  Raises if not found or expired.

    Each request_uri is single-use — consumed on first retrieval.
    """
    _purge_expired()

    entry = _PAR_STORE.pop(request_uri, None)
    if not entry:
        from utils.errors import ValidationError
        raise ValidationError("Invalid or expired request_uri")

    if entry["expires_at"] < time.time():
        from utils.errors import ValidationError
        raise ValidationError("PAR request has expired")

    logger.info("par.consumed request_uri=%s client_id=%s", request_uri[:50], entry["client_id"])
    return entry["params"]


def get_par_stats() -> dict:
    _purge_expired()
    return {"pending_requests": len(_PAR_STORE)}
