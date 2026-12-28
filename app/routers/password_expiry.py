"""Password expiry router — configure and check password rotation enforcement."""

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel
from services.password_expiry import (
    check_password_expiry,
    configure,
    get_config,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/password-expiry", tags=["password-policy"])


class ExpiryConfigRequest(BaseModel):
    max_age_days: int = 90
    warning_days: int = 14
    enabled: bool = True


@router.get("/config")
async def get_expiry_config(
    admin: User = Depends(require_superadmin),
):
    """Get current password expiration configuration."""
    return success_response("PASSWORD_EXPIRY.CONFIG", get_config())


@router.put("/config")
async def set_expiry_config(
    body: ExpiryConfigRequest,
    admin: User = Depends(require_superadmin),
):
    """Configure password expiration policy."""
    config = configure(**body.model_dump())
    return success_response("PASSWORD_EXPIRY.CONFIG.SET", config)


@router.get("/check")
async def check_my_password_expiry(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check if the current user's password has expired."""
    try:
        result = await check_password_expiry(db, user.id)
        return success_response("PASSWORD_EXPIRY.CHECK", result)
    except BastionError as e:
        return error_response("PASSWORD_EXPIRY.CHECK", e.code, e.message)


@router.get("/check/{user_id}")
async def admin_check_password_expiry(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: Check if a user's password has expired."""
    try:
        result = await check_password_expiry(db, user_id)
        return success_response("PASSWORD_EXPIRY.CHECK", result)
    except BastionError as e:
        return error_response("PASSWORD_EXPIRY.CHECK", e.code, e.message)
