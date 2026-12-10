"""Step-up authentication — require the user to re-verify their password or MFA
before performing sensitive operations (e.g. change email, export data, revoke keys).

Usage:
    from services.step_up_auth import require_step_up, issue_step_up_token, verify_step_up_token

The caller issues a short-lived step-up JWT, the client re-authenticates,
and the sensitive endpoint verifies the token before proceeding.
"""

from __future__ import annotations

import secrets

from utils.security import create_access_token, decode_token

# Step-up tokens expire after this many minutes
STEP_UP_TTL_MINUTES = 5

# In-memory set of invalidated step-up JTIs (cleared on restart — that's fine,
# tokens only live 5 min so collisions are extremely unlikely across restarts).
_used_jtis: set[str] = set()


def issue_step_up_token(user_id: str, scope: str = "step_up") -> str:
    """Issue a short-lived step-up token for a specific user and scope."""
    jti = secrets.token_urlsafe(16)
    token = create_access_token(
        user_id,
        extra={"jti": jti, "scope": scope},
        token_type="step_up",
        expires_minutes=STEP_UP_TTL_MINUTES,
    )
    return token


def verify_step_up_token(token: str, user_id: str, scope: str = "step_up") -> bool:
    """Verify a step-up token. Returns True if valid and not already used.

    Invalidates the token after verification (single-use).
    """
    payload = decode_token(token)
    if not payload:
        return False
    if payload.get("type") != "step_up":
        return False
    if payload.get("sub") != user_id:
        return False
    if payload.get("scope") != scope:
        return False

    jti = payload.get("jti", "")
    if jti in _used_jtis:
        return False

    _used_jtis.add(jti)
    return True


def require_step_up(token: str | None, user_id: str, scope: str = "step_up") -> dict:
    """Validate a step-up token and return result dict.

    Returns {"ok": True} on success, {"ok": False, "reason": str} on failure.
    """
    if not token:
        return {"ok": False, "reason": "step_up_token_required"}
    if verify_step_up_token(token, user_id, scope):
        return {"ok": True}
    return {"ok": False, "reason": "invalid_or_expired_step_up_token"}
