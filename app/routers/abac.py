"""ABAC (Attribute-Based Access Control) routes — policy CRUD and access evaluation.

Wraps services.abac which persists AccessPolicy rows to the DB.
"""

from __future__ import annotations

import services.abac as abac_svc
from database import get_db
from fastapi import APIRouter, Depends, Query
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/abac", tags=["abac", "permissions"])


class CreatePolicyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    effect: str = Field(..., pattern="^(allow|deny)$", description="'allow' or 'deny'")
    resource: str = Field(..., min_length=1, max_length=256)
    action: str = Field(..., min_length=1, max_length=128)
    conditions: dict | None = Field(None, description="Optional condition dict (ip_range, time_range, roles, min_auth_level)")
    priority: int = Field(0, ge=0, le=1000)


class UpdatePolicyRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=128)
    effect: str | None = Field(None, pattern="^(allow|deny)$")
    resource: str | None = None
    action: str | None = None
    conditions: dict | None = None
    priority: int | None = None
    is_active: bool | None = None


class EvaluateRequest(BaseModel):
    resource: str = Field(..., min_length=1, max_length=256)
    action: str = Field(..., min_length=1, max_length=128)
    context: dict = Field(default_factory=dict,
                          description="Evaluation context: ip, time, user_roles, auth_level, etc.")


@router.post("/policies")
async def create_policy(
    body: CreatePolicyRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new ABAC policy (superadmin only)."""
    try:
        policy = await abac_svc.create_policy(
            name=body.name,
            effect=body.effect,
            resource=body.resource,
            action=body.action,
            conditions=body.conditions,
            priority=body.priority,
            db=db,
        )
        return success_response("ABAC.CREATE_POLICY", {
            "id": policy.id,
            "name": policy.name,
            "effect": policy.effect,
            "resource": policy.resource,
            "action": policy.action,
            "conditions": policy.conditions_json,
            "priority": policy.priority,
            "is_active": policy.is_active,
        })
    except BastionError as e:
        return error_response("ABAC.CREATE_POLICY", e.code, e.message)
    except Exception as e:
        return error_response("ABAC.CREATE_POLICY", "INTERNAL_ERROR", internal_message("ABAC.CREATE_POLICY", e))


@router.get("/policies")
async def list_policies(
    resource: str | None = Query(None, description="Filter by resource name"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all ABAC policies, optionally filtered by resource."""
    try:
        policies = await abac_svc.list_policies(db, resource=resource)
        return success_response("ABAC.LIST_POLICIES", {
            "policies": [
                {
                    "id": p.id,
                    "name": p.name,
                    "effect": p.effect,
                    "resource": p.resource,
                    "action": p.action,
                    "conditions": p.conditions_json,
                    "priority": p.priority,
                    "is_active": p.is_active,
                }
                for p in policies
            ],
            "total": len(policies),
        })
    except BastionError as e:
        return error_response("ABAC.LIST_POLICIES", e.code, e.message)
    except Exception as e:
        return error_response("ABAC.LIST_POLICIES", "INTERNAL_ERROR", internal_message("ABAC.LIST_POLICIES", e))


@router.put("/policies/{policy_id}")
async def update_policy(
    policy_id: int,
    body: UpdatePolicyRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Update an ABAC policy (superadmin only)."""
    try:
        updates = {k: v for k, v in body.model_dump().items() if v is not None}
        policy = await abac_svc.update_policy(policy_id, updates, db)
        return success_response("ABAC.UPDATE_POLICY", {
            "id": policy.id,
            "name": policy.name,
            "effect": policy.effect,
            "resource": policy.resource,
            "action": policy.action,
            "conditions": policy.conditions_json,
            "priority": policy.priority,
            "is_active": policy.is_active,
        })
    except BastionError as e:
        return error_response("ABAC.UPDATE_POLICY", e.code, e.message)
    except Exception as e:
        return error_response("ABAC.UPDATE_POLICY", "INTERNAL_ERROR", internal_message("ABAC.UPDATE_POLICY", e))


@router.delete("/policies/{policy_id}")
async def delete_policy(
    policy_id: int,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Delete an ABAC policy (superadmin only)."""
    try:
        await abac_svc.delete_policy(policy_id, db)
        return success_response("ABAC.DELETE_POLICY", {"deleted": True, "policy_id": policy_id})
    except BastionError as e:
        return error_response("ABAC.DELETE_POLICY", e.code, e.message)
    except Exception as e:
        return error_response("ABAC.DELETE_POLICY", "INTERNAL_ERROR", internal_message("ABAC.DELETE_POLICY", e))


@router.post("/evaluate")
async def evaluate_access(
    body: EvaluateRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Evaluate whether the current user has access to a resource/action given a context.

    Returns {allowed: bool, matched_policy: str|null, reason: str}.
    """
    try:
        result = await abac_svc.evaluate_access(
            user_id=user.id,
            resource=body.resource,
            action=body.action,
            context=body.context,
            db=db,
        )
        return success_response("ABAC.EVALUATE", result)
    except BastionError as e:
        return error_response("ABAC.EVALUATE", e.code, e.message)
    except Exception as e:
        return error_response("ABAC.EVALUATE", "INTERNAL_ERROR", internal_message("ABAC.EVALUATE", e))
