"""Policy engine router — CRUD and evaluation endpoints.

GET    /policy/            list policies
POST   /policy/            create policy
GET    /policy/{id}        get policy
PUT    /policy/{id}        update policy
DELETE /policy/{id}        delete policy
POST   /policy/eval        evaluate context against all policies
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin
from utils.errors import success_response
import services.policy_engine as policy_svc

router = APIRouter(prefix="/policy", tags=["policy"])


class RuleModel(BaseModel):
    effect: str = "allow"  # "allow" | "deny"
    conditions: list[dict[str, Any]] = []


class PolicyCreateBody(BaseModel):
    name: str
    description: str | None = None
    rules: list[RuleModel] = []
    priority: int = 0
    namespace: str = "default"


class PolicyUpdateBody(BaseModel):
    description: str | None = None
    rules: list[RuleModel] | None = None
    priority: int | None = None
    enabled: bool | None = None


class PolicyEvalBody(BaseModel):
    context: dict[str, Any]
    namespace: str = "default"
    policy_names: list[str] | None = None


@router.get("/")
async def list_policies(
    namespace: str = "default",
    db: AsyncSession = Depends(get_db),
    user=Depends(require_user),
):
    policies = await policy_svc.list_policies(db, namespace=namespace, enabled_only=False)
    return success_response("POLICY.LIST", {"policies": policies, "total": len(policies)})


@router.post("/")
async def create_policy(
    body: PolicyCreateBody,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    rules = [r.model_dump() for r in body.rules]
    p = await policy_svc.create_policy(
        db,
        name=body.name,
        rules=rules,
        description=body.description,
        priority=body.priority,
        namespace=body.namespace,
        created_by=str(user.id),
    )
    await db.commit()
    return success_response("POLICY.CREATE", p)


@router.get("/{policy_id}")
async def get_policy(
    policy_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_user),
):
    p = await policy_svc.get_policy(db, policy_id)
    return success_response("POLICY.GET", p)


@router.put("/{policy_id}")
async def update_policy(
    policy_id: str,
    body: PolicyUpdateBody,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    rules = [r.model_dump() for r in body.rules] if body.rules is not None else None
    p = await policy_svc.update_policy(
        db, policy_id,
        rules=rules,
        description=body.description,
        priority=body.priority,
        enabled=body.enabled,
    )
    await db.commit()
    return success_response("POLICY.UPDATE", p)


@router.delete("/{policy_id}")
async def delete_policy(
    policy_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    deleted = await policy_svc.delete_policy(db, policy_id)
    await db.commit()
    return success_response("POLICY.DELETE", {"deleted": deleted, "policy_id": policy_id})


@router.post("/eval")
async def eval_policy(
    body: PolicyEvalBody,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_user),
):
    result = await policy_svc.eval_policy(
        db,
        context=body.context,
        namespace=body.namespace,
        policy_names=body.policy_names,
    )
    return success_response("POLICY.EVAL", result)
