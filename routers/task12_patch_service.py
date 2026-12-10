"""REST routes for the task12 patch service.

Sprint follow-up #20 — thin read-only status surface backed by
`services.task12_patch` (audit search + reset-token invalidation helpers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/task12-patch-service", tags=["task12_patch_service"])


@router.get("/status")
async def get_task12_patch_service_status(user: User = Depends(require_superadmin)):
    """Return task12 patch service status."""
    return success_response(
        "TASK12_PATCH_SERVICE.STATUS",
        await build_service_status_payload("task12_patch"),
    )
