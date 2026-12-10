"""Entitlement routes — feature gating per product/tier."""

from datetime import datetime
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.entitlements as ent_svc

router = APIRouter(prefix="/entitlements", tags=["entitlements"])


class EntitlementCheckRequest(BaseModel):
    product_id: str
    feature_key: str


class EntitlementSetRequest(BaseModel):
    product_id: str
    feature_key: str
    tier: str = "standard"
    enabled: bool = True
    limit_value: int | None = None
    description: str | None = None


class UserOverrideRequest(BaseModel):
    user_id: str
    feature_key: str
    enabled: bool = True
    limit_value: int | None = None
    reason: str | None = None
    expires_at: datetime | None = None


@router.post("/check")
async def check_entitlement(
    body: EntitlementCheckRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check if the current user is entitled to a feature."""
    try:
        result = await ent_svc.check_entitlement(db, user.id, body.product_id, body.feature_key)
        return success_response("ENTITLEMENT.CHECK", result)
    except BastionError as e:
        return error_response("ENTITLEMENT.CHECK", e.code, e.message)


@router.get("/list")
async def list_entitlements(
    product_id: str = Query(...),
    tier: str | None = Query(None),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all entitlements for a product."""
    try:
        result = await ent_svc.list_entitlements(db, product_id, tier)
        return success_response("ENTITLEMENT.LIST", {"entitlements": result})
    except BastionError as e:
        return error_response("ENTITLEMENT.LIST", e.code, e.message)


@router.post("/set")
async def set_entitlement(
    body: EntitlementSetRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Create or update an entitlement (admin only)."""
    try:
        result = await ent_svc.set_entitlement(
            db, body.product_id, body.feature_key, body.tier,
            body.enabled, body.limit_value, body.description,
        )
        return success_response("ENTITLEMENT.SET", result)
    except BastionError as e:
        return error_response("ENTITLEMENT.SET", e.code, e.message)


@router.post("/override")
async def set_user_override(
    body: UserOverrideRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Set a per-user entitlement override (admin only)."""
    try:
        result = await ent_svc.set_user_override(
            db, body.user_id, body.feature_key,
            body.enabled, body.limit_value, body.reason, body.expires_at,
        )
        return success_response("ENTITLEMENT.OVERRIDE", result)
    except BastionError as e:
        return error_response("ENTITLEMENT.OVERRIDE", e.code, e.message)


@router.delete("/{entitlement_id}")
async def delete_entitlement(
    entitlement_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete an entitlement (admin only)."""
    try:
        await ent_svc.delete_entitlement(db, entitlement_id)
        return success_response("ENTITLEMENT.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("ENTITLEMENT.DELETE", e.code, e.message)
