"""REST routes for the session limits service.

Read-only status surface exposing whether session-limit enforcement is
active and shallow counters for concurrent session caps. Backed by
`services.session_limits`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/session-limits", tags=["session_limits"])


@router.get("/status")
async def get_session_limits_status(user: User = Depends(require_superadmin)):
    """Return session limits service health: active flag + enforcement counters."""
    return success_response(
        "SESSION_LIMITS.STATUS",
        await build_service_status_payload("session_limits"),
    )
