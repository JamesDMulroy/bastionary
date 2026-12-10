"""Thin status router for the account_lockout service."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/account_lockout", tags=["account_lockout"])


@router.get("/status")
async def account_lockout_status(user: User = Depends(require_superadmin)):
    """Return service status stub for account_lockout."""
    return success_response(
        "ACCOUNT_LOCKOUT.STATUS",
        await build_service_status_payload("account_lockout"),
    )
