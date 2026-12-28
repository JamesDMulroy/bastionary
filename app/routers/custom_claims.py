"""Custom claims router — manage per-user JWT custom claims."""

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel
from services.custom_claims import (
    delete_claims,
    get_claims,
    merge_public_claims,
    set_private_claims,
    set_public_claims,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, public_message, success_response

router = APIRouter(prefix="/claims", tags=["custom-claims"])


class ClaimsRequest(BaseModel):
    claims: dict


# ── User endpoints (own claims) ──────────────────────────────────────────────

@router.get("/me")
async def get_my_claims(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await get_claims(db, user.id)
        return success_response("CLAIMS.GET", data)
    except BastionError as e:
        return error_response("CLAIMS.GET", e.code, e.message)


# ── Admin endpoints (any user) ───────────────────────────────────────────────

@router.get("/users/{user_id}")
async def admin_get_claims(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await get_claims(db, user_id)
        return success_response("CLAIMS.GET", data)
    except BastionError as e:
        return error_response("CLAIMS.GET", e.code, e.message)


@router.put("/users/{user_id}/public")
async def admin_set_public_claims(
    user_id: str,
    body: ClaimsRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await set_public_claims(db, user_id, body.claims)
        return success_response("CLAIMS.SET_PUBLIC", data)
    except ValueError as e:
        return error_response("CLAIMS.SET_PUBLIC", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("CLAIMS.SET_PUBLIC", e.code, e.message)


@router.put("/users/{user_id}/private")
async def admin_set_private_claims(
    user_id: str,
    body: ClaimsRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await set_private_claims(db, user_id, body.claims)
        return success_response("CLAIMS.SET_PRIVATE", data)
    except ValueError as e:
        return error_response("CLAIMS.SET_PRIVATE", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("CLAIMS.SET_PRIVATE", e.code, e.message)


@router.patch("/users/{user_id}/public")
async def admin_merge_public_claims(
    user_id: str,
    body: ClaimsRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        data = await merge_public_claims(db, user_id, body.claims)
        return success_response("CLAIMS.MERGE_PUBLIC", data)
    except ValueError as e:
        return error_response("CLAIMS.MERGE_PUBLIC", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("CLAIMS.MERGE_PUBLIC", e.code, e.message)


@router.delete("/users/{user_id}")
async def admin_delete_claims(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        deleted = await delete_claims(db, user_id)
        if not deleted:
            return error_response("CLAIMS.DELETE", "NOT_FOUND", "No claims found")
        return success_response("CLAIMS.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("CLAIMS.DELETE", e.code, e.message)
