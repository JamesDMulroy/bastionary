"""Tenant-scoped rate-limit admin/inspect router.

Implements [PLANNED] Tenant-scoped rate limits. Companion endpoints to
``middleware.rate_limit`` so the override + check API is reachable over HTTP
per the 100% coverage mandate.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from middleware.auth import require_user, require_superadmin
from middleware.rate_limit import (
    TIER_DEFAULTS,
    check_tenant_quota,
    clear_tenant_override,
    quota_for,
    set_tenant_override,
)
from models.user import User
from utils.errors import ValidationError, success_response

router = APIRouter(prefix="/rate-limit/tenant", tags=["rate-limit", "tenant"])


def _tenant_for(user: User) -> str:
    return getattr(user, "org_id", None) or getattr(user, "tenant_id", None) or user.id


class OverrideIn(BaseModel):
    tenant_id: str
    limit: int = Field(..., gt=0)
    window_s: float = Field(60.0, gt=0)


@router.get("/tiers")
async def list_tiers(_user: User = Depends(require_user)):
    return success_response(
        "RATE.TENANT.TIERS",
        {tier: {"limit": lim, "window_s": w} for tier, (lim, w) in TIER_DEFAULTS.items()},
    )


@router.get("/quota")
async def quota(tier: str = "free", user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    limit, window_s = quota_for(tenant, tier)
    return success_response(
        "RATE.TENANT.QUOTA",
        {"tenant_id": tenant, "tier": tier, "limit": limit, "window_s": window_s},
    )


@router.post("/check")
async def check(tier: str = "free", cost: int = 1, user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    try:
        result = check_tenant_quota(tenant, user_id=user.id, tier=tier, cost=cost)
    except ValueError:
        raise ValidationError("invalid rate limit parameters")
    return success_response("RATE.TENANT.CHECK", result)


@router.post("/override")
async def override(body: OverrideIn, _user: User = Depends(require_superadmin)):
    try:
        set_tenant_override(body.tenant_id, limit=body.limit, window_s=body.window_s)
    except ValueError:
        raise ValidationError("invalid rate limit parameters")
    return success_response(
        "RATE.TENANT.OVERRIDE",
        {"tenant_id": body.tenant_id, "limit": body.limit, "window_s": body.window_s},
    )


@router.delete("/override/{tenant_id}")
async def remove_override(tenant_id: str, _user: User = Depends(require_superadmin)):
    clear_tenant_override(tenant_id)
    return success_response("RATE.TENANT.OVERRIDE_CLEAR", {"tenant_id": tenant_id})
