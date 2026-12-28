"""User metadata router — structured per-user custom data."""

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel
from services.user_metadata import (
    delete_metadata,
    get_metadata,
    merge_app_metadata,
    merge_user_metadata,
    set_app_metadata,
    set_user_metadata,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, public_message, success_response

router = APIRouter(prefix="/metadata", tags=["user-metadata"])


class MetadataRequest(BaseModel):
    metadata: dict


# ── User endpoints (own user_metadata) ───────────────────────────────────────

@router.get("/me")
async def get_my_metadata(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await get_metadata(db, user.id)
        return success_response("METADATA.GET", data)
    except BastionError as e:
        return error_response("METADATA.GET", e.code, e.message)


@router.put("/me")
async def set_my_user_metadata(
    body: MetadataRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Users can set their own user_metadata."""
    try:
        data = await set_user_metadata(db, user.id, body.metadata)
        return success_response("METADATA.SET", data)
    except ValueError as e:
        return error_response("METADATA.SET", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("METADATA.SET", e.code, e.message)


@router.patch("/me")
async def merge_my_user_metadata(
    body: MetadataRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await merge_user_metadata(db, user.id, body.metadata)
        return success_response("METADATA.MERGE", data)
    except ValueError as e:
        return error_response("METADATA.MERGE", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("METADATA.MERGE", e.code, e.message)


# ── Admin endpoints (any user, both app + user metadata) ─────────────────────

@router.get("/users/{user_id}")
async def admin_get_metadata(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await get_metadata(db, user_id)
        return success_response("METADATA.ADMIN.GET", data)
    except BastionError as e:
        return error_response("METADATA.ADMIN.GET", e.code, e.message)


@router.put("/users/{user_id}/app")
async def admin_set_app_metadata(
    user_id: str,
    body: MetadataRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: set app_metadata for any user."""
    try:
        data = await set_app_metadata(db, user_id, body.metadata)
        return success_response("METADATA.ADMIN.SET_APP", data)
    except ValueError as e:
        return error_response("METADATA.ADMIN.SET_APP", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("METADATA.ADMIN.SET_APP", e.code, e.message)


@router.patch("/users/{user_id}/app")
async def admin_merge_app_metadata(
    user_id: str,
    body: MetadataRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await merge_app_metadata(db, user_id, body.metadata)
        return success_response("METADATA.ADMIN.MERGE_APP", data)
    except ValueError as e:
        return error_response("METADATA.ADMIN.MERGE_APP", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("METADATA.ADMIN.MERGE_APP", e.code, e.message)


@router.put("/users/{user_id}/user")
async def admin_set_user_metadata(
    user_id: str,
    body: MetadataRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await set_user_metadata(db, user_id, body.metadata)
        return success_response("METADATA.ADMIN.SET_USER", data)
    except ValueError as e:
        return error_response("METADATA.ADMIN.SET_USER", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("METADATA.ADMIN.SET_USER", e.code, e.message)


@router.delete("/users/{user_id}")
async def admin_delete_metadata(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        deleted = await delete_metadata(db, user_id)
        if not deleted:
            return error_response("METADATA.DELETE", "NOT_FOUND", "No metadata found")
        return success_response("METADATA.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("METADATA.DELETE", e.code, e.message)
