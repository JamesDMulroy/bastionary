"""REST routes for the session geographic service.

Read-only status surface exposing whether session geographic tagging is
active and shallow counters for geo-resolved sessions. Backed by
`services.session_geographic`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/session-geographic", tags=["session_geographic"])


@router.get("/status")
async def get_session_geographic_status(user: User = Depends(require_superadmin)):
    """Return session geographic service health: active flag + geo counters."""
    return success_response(
        "SESSION_GEOGRAPHIC.STATUS",
        await build_service_status_payload("session_geographic"),
    )
