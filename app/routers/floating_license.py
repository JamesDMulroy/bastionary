"""Floating license routes — concurrent seat checkout/release and management."""

from datetime import datetime

import services.floating_license as floating_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/licenses/floating", tags=["license", "floating"])


class CreateFloatingRequest(BaseModel):
    app_id: str
    seat_count: int = Field(..., ge=1, le=10000, description="Total number of named seats")
    concurrent_limit: int = Field(..., ge=1, le=10000, description="Max concurrent active seats")
    tier: str = "standard"
    expires_at: datetime | None = None


class CheckoutSeatRequest(BaseModel):
    license_key: str
    machine_fingerprint: str = Field(..., min_length=1, max_length=255)
    label: str | None = None


class ReleaseSeatRequest(BaseModel):
    license_key: str
    machine_fingerprint: str = Field(..., min_length=1, max_length=255)


@router.post("")
async def create_floating_license(
    body: CreateFloatingRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create a floating license with seat_count total seats and concurrent_limit max concurrent.

    concurrent_limit must be <= seat_count. The license key is returned on creation.
    """
    try:
        lic = await floating_svc.create_floating_license(
            db,
            user_id=user.id,
            app_id=body.app_id,
            seat_count=body.seat_count,
            concurrent_limit=body.concurrent_limit,
            tier=body.tier,
            expires_at=body.expires_at,
        )
        return success_response("LICENSE.CREATE_FLOATING", {
            "id": lic.id,
            "key": lic.key,
            "tier": lic.tier,
            "seat_count": body.seat_count,
            "concurrent_limit": body.concurrent_limit,
            "status": lic.status,
            "expires_at": lic.expires_at.isoformat() if lic.expires_at else None,
        })
    except BastionError as e:
        return error_response("LICENSE.CREATE_FLOATING", e.code, e.message)
    except Exception as e:
        return error_response("LICENSE.CREATE_FLOATING", "INTERNAL_ERROR", internal_message("LICENSE.CREATE_FLOATING", e))


@router.get("/{license_id}/active-seats")
async def list_active_seats(
    license_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List currently active concurrent seat holders for a floating license."""
    try:
        result = await floating_svc.list_active_seats(db, license_id)
        return success_response("LICENSE.LIST_ACTIVE_SEATS", result)
    except BastionError as e:
        return error_response("LICENSE.LIST_ACTIVE_SEATS", e.code, e.message)


@router.post("/checkout")
async def checkout_seat(
    body: CheckoutSeatRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check out a floating seat — machine claims a concurrent slot.

    Enforces concurrent_limit. Returns immediately if this machine already holds a seat.
    """
    try:
        result = await floating_svc.checkout_seat(
            db,
            license_key=body.license_key,
            machine_fingerprint=body.machine_fingerprint,
            label=body.label,
        )
        return success_response("LICENSE.CHECKOUT_SEAT", result)
    except BastionError as e:
        return error_response("LICENSE.CHECKOUT_SEAT", e.code, e.message)


@router.post("/release")
async def release_seat(
    body: ReleaseSeatRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Release a floating seat — machine frees its concurrent slot.

    Frees the slot immediately so another machine can check out.
    """
    try:
        result = await floating_svc.release_seat(
            db,
            license_key=body.license_key,
            machine_fingerprint=body.machine_fingerprint,
        )
        return success_response("LICENSE.RELEASE_SEAT", result)
    except BastionError as e:
        return error_response("LICENSE.RELEASE_SEAT", e.code, e.message)
