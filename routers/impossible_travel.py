"""Thin status router for the impossible_travel service."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/impossible_travel", tags=["impossible_travel"])


@router.get("/status")
async def impossible_travel_status(user: User = Depends(require_superadmin)):
    """Return service status stub for impossible_travel."""
    return success_response(
        "IMPOSSIBLE_TRAVEL.STATUS",
        await build_service_status_payload("impossible_travel"),
    )
