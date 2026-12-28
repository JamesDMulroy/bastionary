"""Role hierarchy router — manage role inheritance."""

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from pydantic import BaseModel
from services.role_hierarchy import (
    get_effective_permissions,
    get_full_tree,
    get_role_hierarchy,
    set_parent_role,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, public_message, success_response

router = APIRouter(prefix="/roles/hierarchy", tags=["roles", "hierarchy"])


class SetParentRequest(BaseModel):
    parent_role_id: str | None = None


@router.get("/tree")
async def get_hierarchy_tree(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get the full role hierarchy tree."""
    try:
        tree = await get_full_tree(db)
        return success_response("ROLE.HIERARCHY.TREE", {"tree": tree})
    except BastionError as e:
        return error_response("ROLE.HIERARCHY.TREE", e.code, e.message)


@router.get("/{role_id}")
async def get_hierarchy(
    role_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get ancestors and descendants for a specific role."""
    try:
        data = await get_role_hierarchy(db, role_id)
        return success_response("ROLE.HIERARCHY.GET", data)
    except ValueError as e:
        return error_response("ROLE.HIERARCHY.GET", "NOT_FOUND", public_message(e))
    except BastionError as e:
        return error_response("ROLE.HIERARCHY.GET", e.code, e.message)


@router.put("/{role_id}/parent")
async def set_role_parent(
    role_id: str,
    body: SetParentRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Set or remove a role's parent (establishing hierarchy)."""
    try:
        result = await set_parent_role(db, role_id, body.parent_role_id)
        return success_response("ROLE.HIERARCHY.SET_PARENT", result)
    except ValueError as e:
        return error_response("ROLE.HIERARCHY.SET_PARENT", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("ROLE.HIERARCHY.SET_PARENT", e.code, e.message)


@router.get("/{role_id}/effective-permissions")
async def get_role_effective_permissions(
    role_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get all permissions for a role including inherited from ancestors."""
    try:
        permissions = await get_effective_permissions(db, role_id)
        return success_response("ROLE.HIERARCHY.PERMISSIONS", {
            "role_id": role_id,
            "permissions": permissions,
            "count": len(permissions),
        })
    except ValueError as e:
        return error_response("ROLE.HIERARCHY.PERMISSIONS", "NOT_FOUND", public_message(e))
    except BastionError as e:
        return error_response("ROLE.HIERARCHY.PERMISSIONS", e.code, e.message)
