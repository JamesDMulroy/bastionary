"""Delegated admin routes — list users, update users, CRUD roles.

All endpoints require superadmin. TODO: replace superadmin gate with a
finer-grained delegated-admin permission once services/delegated_admin.py is
fleshed out (currently only a stub class).

TODO: Factor Pydantic models into app/schemas/delegated_admin.py.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from schemas.user import UserOut
from utils.errors import (
    BastionError,
    error_response,
    success_response,
)
import services.user as user_svc
import services.permission as perm_svc

router = APIRouter(prefix="/delegated-admin", tags=["admin", "delegated-admin"])


# ── Pydantic v2 models (TODO: move to app/schemas/delegated_admin.py) ──


class DelegatedUserUpdateParams(BaseModel):
    display_name: str | None = Field(None, max_length=128)
    username: str | None = Field(None, max_length=64)
    avatar_url: str | None = Field(None, max_length=512)
    email: str | None = Field(None, max_length=255)


class CreateRoleParams(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    description: str | None = Field(None, max_length=256)


# ── Routes ────────────────────────────────────────────────────────────────────


@router.get("/users")
async def list_users(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """List all users (delegated-admin scope)."""
    try:
        result = await db.execute(select(User))
        users = result.scalars().all()
        return success_response(
            "DELEGATED_ADMIN.USERS_LIST",
            {"items": [UserOut.model_validate(u).model_dump() for u in users]},
        )
    except BastionError as e:
        return error_response("DELEGATED_ADMIN.USERS_LIST", e.code, e.message)


@router.put("/users/{user_id}")
async def update_user(
    user_id: str,
    body: DelegatedUserUpdateParams,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Update a user as a delegated admin."""
    try:
        updated = await user_svc.update_user(
            db, user_id, **body.model_dump(exclude_none=True)
        )
        return success_response(
            "DELEGATED_ADMIN.USER_UPDATE",
            UserOut.model_validate(updated).model_dump(),
        )
    except BastionError as e:
        return error_response("DELEGATED_ADMIN.USER_UPDATE", e.code, e.message)


@router.post("/roles")
async def create_role(
    body: CreateRoleParams,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new global role."""
    try:
        role = await perm_svc.create_role(db, name=body.name, description=body.description,
                                          granted_by=admin)
        return success_response(
            "DELEGATED_ADMIN.ROLE_CREATE",
            {
                "id": role.id,
                "name": role.name,
                "description": role.description,
            },
        )
    except BastionError as e:
        return error_response("DELEGATED_ADMIN.ROLE_CREATE", e.code, e.message)


@router.delete("/roles/{role_id}")
async def delete_role(
    role_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Delete a role by id."""
    try:
        await perm_svc.delete_role(db, role_id, granted_by=admin)
        return success_response(
            "DELEGATED_ADMIN.ROLE_DELETE",
            {"deleted": True, "role_id": role_id},
        )
    except BastionError as e:
        return error_response("DELEGATED_ADMIN.ROLE_DELETE", e.code, e.message)
