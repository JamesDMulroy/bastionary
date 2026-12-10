"""REST routes for the geographic session service.

Read-only status surface exposing whether the geo-session tracker is
active and a shallow count of geo-tagged sessions. Backed by
`services.geographic_session`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/geographic-session", tags=["geographic_session"])


@router.get("/status")
async def get_geographic_session_status(user: User = Depends(require_superadmin)):
    """Return geographic session service health: active flag + tracked session count."""
    return success_response(
        "GEOGRAPHIC_SESSION.STATUS",
        await build_service_status_payload("geographic_session"),
    )
