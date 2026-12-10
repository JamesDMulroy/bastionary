"""Guest/anonymous authentication — temporary JWT tokens with limited scope."""

import secrets
from datetime import datetime, timedelta, timezone

from config import get_settings
from utils.errors import AuthError
from utils.security import create_access_token, decode_token


def create_guest_token() -> dict:
    """Create a temporary guest JWT token with limited permissions.

    Guest tokens:
    - Have a 'guest' role with minimal read-only permissions
    - Expire after configurable hours (default 24)
    - Cannot perform write operations
    - Include a unique guest_id for tracking
    """
    settings = get_settings()
    guest_id = f"guest_{secrets.token_hex(16)}"
    expire_minutes = settings.guest_token_expire_hours * 60
    expire = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=settings.guest_token_expire_hours)

    token = create_access_token(
        guest_id,
        extra={"role": "guest", "permissions": ["read:public"]},
        token_type="guest",
        expires_minutes=expire_minutes,
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "guest_id": guest_id,
        "expires_at": expire.isoformat(),
        "permissions": ["read:public"],
    }


def validate_guest_token(token: str) -> dict:
    """Validate a guest token and return its claims."""
    payload = decode_token(token)
    if not payload or payload.get("type") != "guest":
        raise AuthError("Invalid or expired guest token")
    return payload
