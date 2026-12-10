"""Tenant-scoped outbound webhook subscriptions router.

Implements [PLANNED] Tenant-scoped webhooks. CRUD over per-tenant
subscriptions, plus a manual dispatch endpoint useful for self-test from the
admin UI.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from middleware.auth import require_user
from models.user import User
from services import webhooks_outbound as svc
from utils.errors import success_response

logger = logging.getLogger("bastion.webhooks_outbound")

router = APIRouter(prefix="/webhooks-outbound", tags=["webhooks", "outbound", "tenant"])


def _tenant_for(user: User) -> str:
    """Resolve the tenant id from the user. Falls back to the user id when
    no organization is attached so single-tenant dev works out of the box."""
    return getattr(user, "org_id", None) or getattr(user, "tenant_id", None) or user.id


class SubscribeIn(BaseModel):
    url: str = Field(..., description="HTTP(S) destination")
    events: list[str] = Field(..., description="Event types to subscribe to")
    description: str | None = None


class DispatchIn(BaseModel):
    event: str
    payload: dict[str, Any] = Field(default_factory=dict)


@router.get("/events")
async def list_event_types(_user: User = Depends(require_user)):
    return success_response("WEBHOOKS_OUTBOUND.EVENTS", {"events": sorted(svc.EVENT_TYPES)})


@router.get("/subscriptions")
async def list_subs(user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    return success_response(
        "WEBHOOKS_OUTBOUND.LIST",
        {"tenant_id": tenant, "subscriptions": svc.list_subscriptions(tenant)},
    )


@router.post("/subscriptions")
async def create_sub(body: SubscribeIn, user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    try:
        sub = svc.subscribe(tenant, body.url, body.events, description=body.description)
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid subscription parameters")
    return success_response("WEBHOOKS_OUTBOUND.CREATE", sub)


@router.delete("/subscriptions/{sub_id}")
async def delete_sub(sub_id: str, user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    removed = svc.unsubscribe(tenant, sub_id)
    return success_response("WEBHOOKS_OUTBOUND.DELETE", {"removed": removed, "id": sub_id})


@router.post("/dispatch")
async def dispatch(body: DispatchIn, user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    try:
        deliveries = await svc.dispatch(tenant, body.event, body.payload)
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid event or payload")
    return success_response(
        "WEBHOOKS_OUTBOUND.DISPATCH",
        {"event": body.event, "tenant_id": tenant, "deliveries": deliveries},
    )


@router.get("/deliveries")
async def list_deliveries(limit: int = 50, user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    return success_response(
        "WEBHOOKS_OUTBOUND.DELIVERIES",
        {"tenant_id": tenant, "deliveries": svc.list_deliveries(tenant, limit=limit)},
    )


@router.get("/queue")
async def peek_queue(_user: User = Depends(require_user)):
    return success_response("WEBHOOKS_OUTBOUND.QUEUE", {"queue": svc.peek_queue()})
