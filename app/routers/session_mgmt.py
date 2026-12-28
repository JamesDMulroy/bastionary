"""Session management routes — active sessions, trusted devices.

Note: Core session list/revoke lives in routers/sessions.py.
This module provides supplementary device trust management.
"""

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel, Field
from services.session_manager import list_trusted_devices
from services.session_manager import revoke_trusted_device as svc_revoke_trusted_device
from services.session_manager import trust_device as svc_trust_device
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/sessions", tags=["sessions"])


class TrustDeviceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    fingerprint: str = Field(min_length=1, max_length=512)


@router.post("/trust-device")
async def trust_device_route(
    body: TrustDeviceRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Trust a device for the authenticated user."""
    try:
        result = await svc_trust_device(user.id, body.fingerprint, body.name, db)
        return success_response("SESSIONS.TRUST_DEVICE", result)
    except BastionError as e:
        return error_response("SESSIONS.TRUST_DEVICE", e.code, e.message)


@router.get("/trusted-devices")
async def get_trusted_devices(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List trusted devices for the authenticated user."""
    try:
        devices = await list_trusted_devices(user.id, db)
        return success_response("SESSIONS.TRUSTED_DEVICES", {"devices": devices})
    except BastionError as e:
        return error_response("SESSIONS.TRUSTED_DEVICES", e.code, e.message)


@router.delete("/trusted-devices/{device_id}")
async def revoke_trusted_device(
    device_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke a trusted device."""
    try:
        result = await svc_revoke_trusted_device(device_id, db)
        return success_response("SESSIONS.REVOKE_DEVICE", result)
    except BastionError as e:
        return error_response("SESSIONS.REVOKE_DEVICE", e.code, e.message)
