"""REST routes for the monthly-active-user tracking service.

Read-only status surface exposing whether MAU counters are running and
a shallow current-period count. Backed by `services.mau_tracking`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/mau-tracking", tags=["mau_tracking"])


@router.get("/status")
async def get_mau_tracking_status(user: User = Depends(require_superadmin)):
    """Return MAU tracking service health: active flag + period counters."""
    return success_response(
        "MAU_TRACKING.STATUS",
        await build_service_status_payload("mau_tracking"),
    )
