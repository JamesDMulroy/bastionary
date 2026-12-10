"""REST routes for the session service.

Sprint follow-up #13 — thin read-only status surface backed by
`services.session_service` (session lifecycle operations).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/session-service", tags=["session_service"])


@router.get("/status")
async def get_session_service_status(user: User = Depends(require_superadmin)):
    """Return session service status."""
    return success_response(
        "SESSION_SERVICE.STATUS",
        await build_service_status_payload("session_service"),
    )
