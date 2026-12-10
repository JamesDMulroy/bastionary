"""Thin status router for the token_rotation service."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/token_rotation", tags=["token_rotation"])


@router.get("/status")
async def token_rotation_status(user: User = Depends(require_superadmin)):
    """Return service status stub for token_rotation."""
    return success_response(
        "TOKEN_ROTATION.STATUS",
        await build_service_status_payload("token_rotation"),
    )
