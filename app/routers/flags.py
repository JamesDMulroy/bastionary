"""REST feature flags routes — create, evaluate, override, manage flags."""

from typing import Any

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel
from services.feature_flags import (
    bulk_evaluate,
    create_flag,
    delete_flag,
    evaluate_flag,
    get_flag,
    get_team_overrides,
    get_user_overrides,
    list_flags,
    remove_team_override,
    remove_user_override,
    set_team_override,
    set_user_override,
    update_flag,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import error_response, success_response

router = APIRouter(prefix="/flags", tags=["feature-flags"])


# -- Schemas ------------------------------------------------------------------

class FlagCreateRequest(BaseModel):
    code: str
    name: str
    description: str = ""
    flag_type: str = "boolean"
    tiers: list[str] | None = None
    rollout_percentage: int = 100
    segment_rules: list[dict[str, Any]] | None = None
    enabled: bool = True
    metadata: dict[str, Any] | None = None


class FlagUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    flag_type: str | None = None
    tiers: list[str] | None = None
    rollout_percentage: int | None = None
    segment_rules: list[dict[str, Any]] | None = None
    enabled: bool | None = None
    metadata: dict[str, Any] | None = None


class FlagEvaluateRequest(BaseModel):
    flag_code: str
    user_id: str | None = None
    user_tier: str = "free"
    team_id: str | None = None
    user_attrs: dict[str, Any] | None = None


class FlagBulkEvaluateRequest(BaseModel):
    flag_codes: list[str]
    user_id: str | None = None
    user_tier: str = "free"
    team_id: str | None = None
    user_attrs: dict[str, Any] | None = None


class FlagOverrideRequest(BaseModel):
    flag_code: str
    enabled: bool


class FlagDeleteRequest(BaseModel):
    code: str


def _flag_dict(flag) -> dict:
    return {
        "code": flag.code,
        "name": flag.name,
        "description": flag.description,
        "enabled": flag.enabled,
        "flag_type": flag.flag_type,
        "tiers": flag.tiers,
        "rollout_percentage": flag.rollout_percentage,
        "segment_rules": flag.segment_rules,
        "metadata": flag.metadata,
    }


# -- Endpoints ----------------------------------------------------------------

@router.post("/create")
async def flags_create(
    body: FlagCreateRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    flag = await create_flag(db, **body.model_dump())
    return success_response("FLAGS.CREATE", _flag_dict(flag))


@router.get("/list")
async def flags_list(
    tier: str | None = None,
    include_disabled: bool = False,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    flags = await list_flags(db, tier=tier, include_disabled=include_disabled)
    return success_response("FLAGS.LIST", {
        "flags": [_flag_dict(f) for f in flags],
        "total": len(flags),
    })


@router.get("/{code}")
async def flags_get(
    code: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    flag = await get_flag(db, code)
    if not flag:
        return error_response("FLAGS.GET", "NOT_FOUND", f"Flag '{code}' not found")
    return success_response("FLAGS.GET", _flag_dict(flag))


@router.post("/evaluate")
async def flags_evaluate(
    body: FlagEvaluateRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    result = await evaluate_flag(
        db,
        flag_code=body.flag_code,
        user_id=body.user_id or user.id,
        user_tier=body.user_tier,
        team_id=body.team_id,
        user_attrs=body.user_attrs,
    )
    return success_response("FLAGS.EVALUATE", {
        "flag_code": body.flag_code,
        "enabled": result,
    })


@router.post("/evaluate-bulk")
async def flags_evaluate_bulk(
    body: FlagBulkEvaluateRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    results = await bulk_evaluate(
        db,
        flag_codes=body.flag_codes,
        user_id=body.user_id or user.id,
        user_tier=body.user_tier,
        team_id=body.team_id,
        user_attrs=body.user_attrs,
    )
    return success_response("FLAGS.EVALUATE_BULK", {"results": results})


@router.patch("/{code}")
async def flags_update(
    code: str,
    body: FlagUpdateRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    updates = body.model_dump(exclude_none=True)
    flag = await update_flag(db, code, **updates)
    if not flag:
        return error_response("FLAGS.UPDATE", "NOT_FOUND", f"Flag '{code}' not found")
    return success_response("FLAGS.UPDATE", _flag_dict(flag))


@router.delete("/{code}")
async def flags_delete(
    code: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_flag(db, code)
    if not deleted:
        return error_response("FLAGS.DELETE", "NOT_FOUND", f"Flag '{code}' not found")
    return success_response("FLAGS.DELETE", {"deleted": True, "code": code})


# -- Overrides ----------------------------------------------------------------

@router.post("/override/user/{user_id}")
async def flags_set_user_override(
    user_id: str,
    body: FlagOverrideRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    await set_user_override(db, user_id, body.flag_code, body.enabled)
    return success_response("FLAGS.OVERRIDE_USER", {
        "user_id": user_id,
        "flag_code": body.flag_code,
        "enabled": body.enabled,
    })


@router.delete("/override/user/{user_id}/{flag_code}")
async def flags_remove_user_override(
    user_id: str,
    flag_code: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    removed = await remove_user_override(db, user_id, flag_code)
    if not removed:
        return error_response("FLAGS.REMOVE_OVERRIDE_USER", "NOT_FOUND", "Override not found")
    return success_response("FLAGS.REMOVE_OVERRIDE_USER", {"removed": True})


@router.get("/override/user/{user_id}")
async def flags_get_user_overrides(
    user_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    overrides = await get_user_overrides(db, user_id)
    return success_response("FLAGS.USER_OVERRIDES", {"user_id": user_id, "overrides": overrides})


@router.post("/override/team/{team_id}")
async def flags_set_team_override(
    team_id: str,
    body: FlagOverrideRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    await set_team_override(db, team_id, body.flag_code, body.enabled)
    return success_response("FLAGS.OVERRIDE_TEAM", {
        "team_id": team_id,
        "flag_code": body.flag_code,
        "enabled": body.enabled,
    })


@router.delete("/override/team/{team_id}/{flag_code}")
async def flags_remove_team_override(
    team_id: str,
    flag_code: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    removed = await remove_team_override(db, team_id, flag_code)
    if not removed:
        return error_response("FLAGS.REMOVE_OVERRIDE_TEAM", "NOT_FOUND", "Override not found")
    return success_response("FLAGS.REMOVE_OVERRIDE_TEAM", {"removed": True})


@router.get("/override/team/{team_id}")
async def flags_get_team_overrides(
    team_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    overrides = await get_team_overrides(db, team_id)
    return success_response("FLAGS.TEAM_OVERRIDES", {"team_id": team_id, "overrides": overrides})
