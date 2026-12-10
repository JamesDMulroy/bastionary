"""REST routes for the license machines service.

Read-only status surface exposing whether per-machine license binding
and activation tracking is active. Backed by `services.license_machines`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/license-machines", tags=["license_machines"])


@router.get("/status")
async def get_license_machines_status(user: User = Depends(require_superadmin)):
    """Return license machines service health: active flag + counters."""
    return success_response(
        "LICENSE_MACHINES.STATUS",
        await build_service_status_payload("license_machines"),
    )
