"""Device Authorization Flow (RFC 8628) router.

Endpoints:
- POST /device/authorize — client requests device+user code
- GET  /device/verify    — look up pending request by user_code (for UI)
- POST /device/approve   — user approves device authorization
- POST /device/deny      — user denies device authorization
- POST /device/token     — client polls for token after approval
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import error_response, success_response
from utils.security import create_access_token, create_refresh_token
from services.device_auth import (
    create_device_authorization,
    verify_user_code,
    approve_device,
    deny_device,
    poll_device_token,
)

router = APIRouter(prefix="/device", tags=["device-auth"])


class DeviceAuthorizeRequest(BaseModel):
    client_id: str
    scope: str = "openid"


class DeviceApproveRequest(BaseModel):
    user_code: str


class DeviceTokenRequest(BaseModel):
    device_code: str
    client_id: str
    grant_type: str = "urn:ietf:params:oauth:grant-type:device_code"


@router.post("/authorize")
async def device_authorize(
    body: DeviceAuthorizeRequest,
    db: AsyncSession = Depends(get_db),
):
    """Request device authorization. Returns device_code, user_code, verification_uri.

    No auth required — called by the native app before user is authenticated.
    """
    result = await create_device_authorization(db, body.client_id, body.scope)
    return success_response("DEVICE.AUTHORIZE", result)


@router.get("/verify")
async def device_verify(
    code: str = Query(..., description="User code displayed on device"),
    db: AsyncSession = Depends(get_db),
):
    """Look up a pending device auth request by user_code (used by approval UI)."""
    info = await verify_user_code(db, code)
    if not info:
        return error_response("DEVICE.VERIFY", "NOT_FOUND", "Invalid or expired user code")
    return success_response("DEVICE.VERIFY", info)


@router.post("/approve")
async def device_approve(
    body: DeviceApproveRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """User approves the device authorization. Requires authenticated user."""
    ok = await approve_device(db, body.user_code, user.id)
    if not ok:
        return error_response("DEVICE.APPROVE", "NOT_FOUND", "Invalid or expired user code")
    return success_response("DEVICE.APPROVE", {"approved": True, "user_code": body.user_code})


@router.post("/deny")
async def device_deny(
    body: DeviceApproveRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """User denies the device authorization."""
    ok = await deny_device(db, body.user_code)
    if not ok:
        return error_response("DEVICE.DENY", "NOT_FOUND", "Invalid or expired user code")
    return success_response("DEVICE.DENY", {"denied": True, "user_code": body.user_code})


@router.post("/token")
async def device_token(
    body: DeviceTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Client polls for token. Returns tokens when user approves, or RFC 8628 error codes.

    No auth required — the device_code acts as proof.
    """
    result = await poll_device_token(db, body.device_code, body.client_id)

    if "error" in result:
        # covers: BAS-036
        # Keep the protocol response intact while reporting a safe fixed reason.
        from services.refusal_monitor import report_refusal
        reason_codes = {
            "authorization_pending": "AUTHORIZATION_PENDING",
            "slow_down": "SLOW_DOWN",
            "access_denied": "ACCESS_DENIED",
            "expired_token": "EXPIRED_TOKEN",
            "invalid_device_code": "INVALID_DEVICE_CODE",
        }
        error_code = result.get("error")
        safe_reason = reason_codes.get(error_code, "REFUSED") if isinstance(error_code, str) else "REFUSED"
        report_refusal("DEVICE.TOKEN", safe_reason, monitor_source="device_token")
        # RFC 8628 specifies these should be returned as 400 with error/error_description
        # except authorization_pending and slow_down which are also 400
        return {
            "ok": False,
            "error": result["error"],
            "error_description": result.get("error_description", ""),
        }

    if result.get("status") == "approved":
        user_id = result["user_id"]
        access_token = create_access_token(user_id)
        refresh_token = create_refresh_token(user_id)
        return success_response("DEVICE.TOKEN", {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "scope": result.get("scope", "openid"),
        })

    return error_response("DEVICE.TOKEN", "UNEXPECTED", "Unexpected state")
