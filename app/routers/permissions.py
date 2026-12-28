"""REST permission and role routes."""

import services.permission as perm_svc
from database import get_db
from fastapi import APIRouter, Depends, Query
from middleware.auth import require_user
from models.user import User
from schemas.permission import (
    AssignRoleParams,
    CheckPermParams,
    RemoveRoleParams,
    RoleCreateParams,
    RoleUpdateParams,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/permissions", tags=["permissions"])


@router.post("/roles")
async def create_role(body: RoleCreateParams, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        role = await perm_svc.create_role(db, granted_by=user, **body.model_dump())
        return success_response("ROLE.CREATE", {"id": role.id, "name": role.name})
    except BastionError as e:
        return error_response("ROLE.CREATE", e.code, e.message)


@router.get("/roles/{role_id}")
async def get_role(role_id: str, user: User = Depends(require_user),
                   db: AsyncSession = Depends(get_db)):
    try:
        role = await perm_svc.get_role(db, role_id)
        await perm_svc.ensure_can_view_team_roles(db, user, role.get("team_id"))
        return success_response("ROLE.GET", role)
    except BastionError as e:
        return error_response("ROLE.GET", e.code, e.message)


@router.patch("/roles/{role_id}")
async def update_role(role_id: str, body: RoleUpdateParams,
                      user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        payload = body.model_dump(exclude_none=True)
        # Path role_id wins; drop any role_id duplicated in the body.
        payload.pop("role_id", None)
        role = await perm_svc.update_role(db, role_id, granted_by=user, **payload)
        return success_response("ROLE.UPDATE", {"id": role.id, "name": role.name})
    except BastionError as e:
        return error_response("ROLE.UPDATE", e.code, e.message)


@router.delete("/roles/{role_id}")
async def delete_role(role_id: str, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        await perm_svc.delete_role(db, role_id, granted_by=user)
        return success_response("ROLE.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("ROLE.DELETE", e.code, e.message)


@router.get("/roles")
async def list_roles(
    team_id: str | None = Query(None),
    page: int = Query(1),
    per_page: int = Query(50),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        await perm_svc.ensure_can_view_team_roles(db, user, team_id)
        result = await perm_svc.list_roles(db, team_id=team_id, page=page, per_page=per_page)
        return success_response("ROLE.LIST", result)
    except BastionError as e:
        return error_response("ROLE.LIST", e.code, e.message)


@router.get("/")
async def list_permissions(
    category: str | None = Query(None),
    app_id: str | None = Query(None),
    page: int = Query(1),
    per_page: int = Query(100),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await perm_svc.list_permissions(db, category=category, app_id=app_id,
                                                  page=page, per_page=per_page)
        return success_response("PERM.LIST", result)
    except BastionError as e:
        return error_response("PERM.LIST", e.code, e.message)


@router.post("/assign")
async def assign_role(body: AssignRoleParams, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        # Pass the full User object (NOT user.id) so the service layer can
        # enforce the privilege-escalation guard.
        ur = await perm_svc.assign_role(db, granted_by=user, **body.model_dump())
        return success_response("PERM.ASSIGN_ROLE", {
            "user_id": ur.user_id, "role_id": ur.role_id, "team_id": ur.team_id,
        })
    except BastionError as e:
        return error_response("PERM.ASSIGN_ROLE", e.code, e.message)


@router.post("/remove")
async def remove_role(body: RemoveRoleParams, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        await perm_svc.remove_role(db, granted_by=user, **body.model_dump())
        return success_response("PERM.REMOVE_ROLE", {"removed": True})
    except BastionError as e:
        return error_response("PERM.REMOVE_ROLE", e.code, e.message)


@router.post("/check")
async def check_permission(body: CheckPermParams, user: User = Depends(require_user),
                           db: AsyncSession = Depends(get_db)):
    try:
        perm_svc.ensure_can_view_user(user, body.user_id)
        has_perm = await perm_svc.check_permission(db, **body.model_dump())
        return success_response("PERM.CHECK", {"has_permission": has_perm})
    except BastionError as e:
        return error_response("PERM.CHECK", e.code, e.message)


@router.get("/user/{user_id}")
async def get_user_permissions(
    user_id: str,
    team_id: str | None = Query(None),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        perm_svc.ensure_can_view_user(user, user_id)
        result = await perm_svc.get_user_permissions(db, user_id, team_id=team_id)
        return success_response("PERM.USER_PERMS", result)
    except BastionError as e:
        return error_response("PERM.USER_PERMS", e.code, e.message)
