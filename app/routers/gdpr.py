"""GDPR routes — data export, anonymization, retention policy, purge."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin
from models.user import User
from services.gdpr import export_user_data, anonymize_user, get_data_retention_policy, purge_expired_data
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/gdpr", tags=["gdpr"])


@router.get("/me/export")
async def export_my_data(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Export the authenticated user's own data (GDPR data portability)."""
    try:
        data = await export_user_data(db, user.id)
        return success_response("GDPR.EXPORT", data)
    except BastionError as e:
        return error_response("GDPR.EXPORT", e.code, e.message)


@router.get("/users/{user_id}/export")
async def export_user_data_route(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Export a user's data (admin only)."""
    try:
        data = await export_user_data(db, user_id)
        return success_response("GDPR.EXPORT", data)
    except BastionError as e:
        return error_response("GDPR.EXPORT", e.code, e.message)


@router.delete("/me/data")
async def delete_my_data(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Anonymize the authenticated user's data (GDPR right to erasure)."""
    try:
        result = await anonymize_user(db, user.id)
        return success_response("GDPR.DELETE", result)
    except BastionError as e:
        return error_response("GDPR.DELETE", e.code, e.message)


@router.delete("/users/{user_id}/data")
async def delete_user_data_route(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Anonymize a user's data (admin only)."""
    try:
        result = await anonymize_user(db, user_id)
        return success_response("GDPR.DELETE", result)
    except BastionError as e:
        return error_response("GDPR.DELETE", e.code, e.message)


@router.get("/retention-policy")
async def get_retention_policy_route(
    user: User = Depends(require_user),
):
    """Get the data retention policy."""
    try:
        policy = await get_data_retention_policy()
        return success_response("GDPR.RETENTION_POLICY", policy)
    except BastionError as e:
        return error_response("GDPR.RETENTION_POLICY", e.code, e.message)


@router.post("/purge")
async def purge_data_route(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Purge expired data per retention policy (admin only)."""
    try:
        result = await purge_expired_data(db)
        return success_response("GDPR.PURGE", result)
    except BastionError as e:
        return error_response("GDPR.PURGE", e.code, e.message)
