"""REST routes for the session analytics service.

Read-only status surface exposing whether session analytics aggregation
is active and shallow counters for tracked session events. Backed by
`services.session_analytics`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/session-analytics", tags=["session_analytics"])


@router.get("/status")
async def get_session_analytics_status(user: User = Depends(require_superadmin)):
    """Return session analytics service health: active flag + event counters."""
    return success_response(
        "SESSION_ANALYTICS.STATUS",
        await build_service_status_payload("session_analytics"),
    )
