"""REST routes for the delta-update service.

Read-only status surface for the binary delta patch generator. Reports
whether the preferred bsdiff4 backend is available or if the service is
running on the zlib fallback. Backed by `services.delta_updates`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/delta-updates", tags=["delta_updates"])


@router.get("/status")
async def get_delta_updates_status(user: User = Depends(require_superadmin)):
    """Return delta-update service health: backend in use + algorithm."""
    return success_response(
        "DELTA_UPDATES.STATUS",
        await build_service_status_payload("delta_updates"),
    )
