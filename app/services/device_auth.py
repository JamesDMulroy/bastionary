"""OAuth 2.0 Device Authorization Flow (RFC 8628).

Enables desktop/CLI apps to authenticate users by displaying a code
that the user enters on a browser-accessible device. Critical for native
apps that cannot host a redirect URI.

Flow:
1. Client calls POST /device/authorize -> gets device_code, user_code, verification_uri
2. User visits verification_uri, enters user_code, logs in + approves
3. Client polls POST /device/token with device_code until approved/denied/expired
"""

import logging
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.device_auth import DeviceAuthGrant
from models.user import User
from utils.errors import AuthError

logger = logging.getLogger("bastion.device_auth")

# Configuration
DEVICE_CODE_LIFETIME_SECONDS = 600  # 10 minutes
POLLING_INTERVAL_SECONDS = 5
USER_CODE_LENGTH = 8  # e.g. "ABCD-EFGH"

# Backwards-compat alias for callers that still import DeviceAuthRequest
DeviceAuthRequest = DeviceAuthGrant


def _generate_user_code() -> str:
    """Generate a human-readable user code like ABCD-EFGH (no ambiguous chars)."""
    # Exclude 0/O, 1/I/L for readability
    chars = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
    half = USER_CODE_LENGTH // 2
    left = "".join(secrets.choice(chars) for _ in range(half))
    right = "".join(secrets.choice(chars) for _ in range(half))
    return f"{left}-{right}"


async def create_device_authorization(
    db: AsyncSession,
    client_id: str,
    scope: str = "openid",
) -> dict:
    """Create a new device authorization request (Step 1 of flow).

    Returns device_code, user_code, verification_uri, etc.
    """
    device_code = secrets.token_urlsafe(32)
    user_code = _generate_user_code()
    expires_at = (datetime.now(timezone.utc) + timedelta(seconds=DEVICE_CODE_LIFETIME_SECONDS)).replace(tzinfo=None)

    request = DeviceAuthRequest(
        device_code=device_code,
        user_code=user_code,
        client_id=client_id,
        scope=scope,
        expires_at=expires_at,
    )
    db.add(request)
    await db.flush()

    from config import get_settings
    settings = get_settings()
    # The approval page is served by this app, never by a CORS origin.
    base_url = settings.app_url.rstrip("/")

    return {
        "device_code": device_code,
        "user_code": user_code,
        "verification_uri": f"{base_url}/device",
        "verification_uri_complete": f"{base_url}/device?code={user_code}",
        "expires_in": DEVICE_CODE_LIFETIME_SECONDS,
        "interval": POLLING_INTERVAL_SECONDS,
    }


async def verify_user_code(db: AsyncSession, user_code: str) -> dict | None:
    """Look up a device auth request by user_code. Returns request info if found and valid."""
    result = await db.execute(
        select(DeviceAuthRequest).where(
            DeviceAuthRequest.user_code == user_code.upper().replace(" ", ""),
            DeviceAuthRequest.status == "pending",
        )
    )
    request = result.scalar_one_or_none()
    if not request:
        return None

    now = datetime.now(timezone.utc)
    if request.expires_at.tzinfo is None:
        exp = request.expires_at.replace(tzinfo=timezone.utc)
    else:
        exp = request.expires_at

    if now > exp:
        request.status = "expired"
        await db.flush()
        return None

    return {
        "id": request.id,
        "client_id": request.client_id,
        "scope": request.scope,
        "user_code": request.user_code,
        "expires_at": request.expires_at.isoformat(),
    }


async def approve_device(db: AsyncSession, user_code: str, user_id: str) -> bool:
    """User approves the device authorization (Step 2 of flow)."""
    result = await db.execute(
        select(DeviceAuthRequest).where(
            DeviceAuthRequest.user_code == user_code.upper().replace(" ", ""),
            DeviceAuthRequest.status == "pending",
        )
    )
    request = result.scalar_one_or_none()
    if not request:
        return False

    now = datetime.now(timezone.utc)
    if request.expires_at.tzinfo is None:
        exp = request.expires_at.replace(tzinfo=timezone.utc)
    else:
        exp = request.expires_at

    if now > exp:
        request.status = "expired"
        await db.flush()
        return False

    request.status = "approved"
    request.user_id = user_id
    await db.flush()
    return True


async def deny_device(db: AsyncSession, user_code: str) -> bool:
    """User denies the device authorization."""
    result = await db.execute(
        select(DeviceAuthRequest).where(
            DeviceAuthRequest.user_code == user_code.upper().replace(" ", ""),
            DeviceAuthRequest.status == "pending",
        )
    )
    request = result.scalar_one_or_none()
    if not request:
        return False
    request.status = "denied"
    await db.flush()
    return True


async def poll_device_token(db: AsyncSession, device_code: str, client_id: str) -> dict:
    """Client polls for the device token (Step 3 of flow).

    Returns one of:
    - {"status": "approved", "user_id": "...", "access_token": ..., "refresh_token": ...}
      -> a login session was opened; the code is now consumed
    - {"error": "invalid_grant"} -> code already redeemed
    - {"status": "pending"} -> client should keep polling
    - {"error": "slow_down"} -> client is polling too fast
    - {"error": "expired"} -> device code expired
    - {"error": "denied"} -> user denied
    - {"error": "invalid"} -> bad device_code
    """
    result = await db.execute(
        select(DeviceAuthRequest).where(
            DeviceAuthRequest.device_code == device_code,
            DeviceAuthRequest.client_id == client_id,
        )
    )
    request = result.scalar_one_or_none()
    if not request:
        return {"error": "invalid_device_code", "error_description": "Device code not found"}

    now = datetime.now(timezone.utc)

    # Check expiry
    if request.expires_at.tzinfo is None:
        exp = request.expires_at.replace(tzinfo=timezone.utc)
    else:
        exp = request.expires_at

    if now > exp:
        if request.status == "pending":
            request.status = "expired"
            await db.flush()
        return {"error": "expired_token", "error_description": "Device code expired"}

    # Check slow_down (polling faster than interval)
    if request.last_polled_at:
        lp = request.last_polled_at
        if lp.tzinfo is None:
            lp = lp.replace(tzinfo=timezone.utc)
        if (now - lp).total_seconds() < POLLING_INTERVAL_SECONDS:
            return {"error": "slow_down", "error_description": f"Poll every {POLLING_INTERVAL_SECONDS}s"}

    request.last_polled_at = now.replace(tzinfo=None)

    if request.status == "approved":
        await db.flush()
        # RFC 8628: a device code is redeemed once. The conditional update lets
        # exactly one poll win, even when two arrive together.
        won = await db.execute(
            update(DeviceAuthRequest)
            .where(DeviceAuthRequest.id == request.id, DeviceAuthRequest.status == "approved")
            .values(status="consumed")
            .execution_options(synchronize_session="fetch")
        )
        if won.rowcount != 1:
            return {"error": "invalid_grant", "error_description": "Device code already used"}
        user = (await db.execute(select(User).where(User.id == request.user_id))).scalar_one_or_none()
        if user is None:
            return {"error": "access_denied", "error_description": "Account not found"}
        # A real, revocable session: the access token carries its sid, the
        # refresh token is backed by its row, and the sign-in alert is keyed by
        # it (covers: BAS-037).
        from services.auth import create_login_session
        try:
            tokens = await create_login_session(db, user, device=f"device_grant:{client_id}"[:255])
        except AuthError:
            return {"error": "access_denied", "error_description": "Account disabled"}
        return {
            "status": "approved",
            "user_id": request.user_id,
            "scope": request.scope,
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
        }
    elif request.status == "consumed":
        return {"error": "invalid_grant", "error_description": "Device code already used"}
    elif request.status == "denied":
        await db.flush()
        return {"error": "access_denied", "error_description": "User denied the request"}
    else:
        # Still pending
        await db.flush()
        return {"error": "authorization_pending", "error_description": "Waiting for user"}


async def cleanup_expired(db: AsyncSession) -> int:
    """Remove expired device auth requests. Returns count removed."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    result = await db.execute(
        select(DeviceAuthRequest).where(
            DeviceAuthRequest.expires_at < now,
        )
    )
    expired = result.scalars().all()
    count = len(expired)
    for r in expired:
        await db.delete(r)
    await db.flush()
    return count
