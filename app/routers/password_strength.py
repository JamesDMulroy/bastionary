"""Thin status router for the password_strength service."""

from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

from routers._service_status import build_service_status_payload

router = APIRouter(prefix="/password_strength", tags=["password_strength"])


@router.get("/status")
async def password_strength_status(user: User = Depends(require_superadmin)):
    """Return service status stub for password_strength."""
    return success_response(
        "PASSWORD_STRENGTH.STATUS",
        await build_service_status_payload("password_strength"),
    )
