"""REST access control routes — IP rules, bans, logs, and stats."""

from database import get_db
from fastapi import APIRouter, Depends, Query
from middleware.auth import require_superadmin
from models.user import User
from pydantic import BaseModel
from services.access_control import AccessControlService
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import error_response, public_message, success_response

router = APIRouter(prefix="/access", tags=["access-control"])


# -- Schemas ------------------------------------------------------------------

class RuleCreateRequest(BaseModel):
    rule_type: str  # whitelist / blacklist
    ip_or_cidr: str
    reason: str = ""


# -- Rules --------------------------------------------------------------------

@router.get("/rules")
async def list_rules(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    rules = await AccessControlService.list_rules(db)
    return success_response("ACCESS.LIST_RULES", {"rules": rules, "total": len(rules)})


@router.post("/rules")
async def create_rule(
    body: RuleCreateRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        rule = await AccessControlService.create_rule(
            db,
            rule_type=body.rule_type,
            ip_or_cidr=body.ip_or_cidr,
            reason=body.reason,
            created_by=user.id,
        )
    except ValueError as e:
        return error_response("ACCESS.CREATE_RULE", "VALIDATION_ERROR", public_message(e))
    return success_response("ACCESS.CREATE_RULE", rule)


@router.delete("/rules/{rule_id}")
async def delete_rule(
    rule_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    deleted = await AccessControlService.delete_rule(db, rule_id)
    if not deleted:
        return error_response("ACCESS.DELETE_RULE", "NOT_FOUND", "Rule not found")
    return success_response("ACCESS.DELETE_RULE", {"deleted": True, "id": rule_id})


# -- Bans ---------------------------------------------------------------------

@router.get("/bans")
async def list_bans(
    active_only: bool = True,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    bans = await AccessControlService.list_bans(db, active_only=active_only)
    return success_response("ACCESS.LIST_BANS", {"bans": bans, "total": len(bans)})


@router.post("/bans/{ip}/unban")
async def unban_ip(
    ip: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    unbanned = await AccessControlService.unban_ip(db, ip)
    if not unbanned:
        return error_response("ACCESS.UNBAN", "NOT_FOUND", f"No active ban for {ip}")
    return success_response("ACCESS.UNBAN", {"ip": ip, "unbanned": True})


# -- Logs ---------------------------------------------------------------------

@router.get("/logs")
async def get_logs(
    ip: str | None = Query(None),
    action: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    data = await AccessControlService.get_logs(db, ip=ip, action=action, limit=limit, offset=offset)
    return success_response("ACCESS.LOGS", data)


# -- Stats --------------------------------------------------------------------

@router.get("/stats")
async def get_stats(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    stats = await AccessControlService.get_stats(db)
    return success_response("ACCESS.STATS", stats)
