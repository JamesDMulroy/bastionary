"""Trusted devices router — manage trusted device registrations."""

from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel
from services.trusted_devices import (
    is_trusted_device,
    list_trusted_devices,
    revoke_all_devices,
    revoke_device,
    trust_device,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/devices/trusted", tags=["devices", "security"])


class TrustDeviceRequest(BaseModel):
    device_name: str = ""
    trust_days: int = 30


@router.post("")
async def mark_device_trusted(
    body: TrustDeviceRequest,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark the current device as trusted (e.g., after MFA verification)."""
    try:
        ip = get_client_ip(request, default="127.0.0.1")
        ua = request.headers.get("user-agent", "")
        result = await trust_device(db, user.id, ip, ua,
                                     device_name=body.device_name,
                                     trust_days=body.trust_days)
        return success_response("DEVICE.TRUST", result)
    except BastionError as e:
        return error_response("DEVICE.TRUST", e.code, e.message)


@router.get("/check")
async def check_device_trusted(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check if the current device is trusted."""
    ip = get_client_ip(request, default="127.0.0.1")
    ua = request.headers.get("user-agent", "")
    trusted = await is_trusted_device(db, user.id, ip, ua)
    return success_response("DEVICE.CHECK", {"trusted": trusted})


@router.get("")
async def list_my_trusted_devices(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all trusted devices for the current user."""
    try:
        devices = await list_trusted_devices(db, user.id)
        return success_response("DEVICE.LIST", {"devices": devices, "count": len(devices)})
    except BastionError as e:
        return error_response("DEVICE.LIST", e.code, e.message)


@router.delete("/{device_id}")
async def revoke_trusted_device(
    device_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke trust for a specific device."""
    try:
        revoked = await revoke_device(db, user.id, device_id)
        if not revoked:
            return error_response("DEVICE.REVOKE", "NOT_FOUND", "Device not found")
        return success_response("DEVICE.REVOKE", {"revoked": True})
    except BastionError as e:
        return error_response("DEVICE.REVOKE", e.code, e.message)


@router.delete("")
async def revoke_all_trusted_devices(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke trust for all devices."""
    try:
        count = await revoke_all_devices(db, user.id)
        return success_response("DEVICE.REVOKE_ALL", {"revoked": count})
    except BastionError as e:
        return error_response("DEVICE.REVOKE_ALL", e.code, e.message)
