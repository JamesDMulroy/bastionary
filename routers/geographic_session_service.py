"""REST routes for the geographic session service.

Sprint follow-up #19 — thin read-only status surface backed by
`services.geographic_session` (geolocation-aware session policy decisions).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/geographic-session-service", tags=["geographic_session_service"])


@router.get("/status")
async def get_geographic_session_service_status(user: User = Depends(require_superadmin)):
    """Return geographic session service status."""
    return success_response(
        "GEOGRAPHIC_SESSION_SERVICE.STATUS",
        await build_service_status_payload("geographic_session"),
    )
