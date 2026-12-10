"""REST routes for the service manager service.

Sprint follow-up #14 - thin read-only status surface backed by
`services.service_manager` (lifecycle/control of internal background services).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/service-manager", tags=["service_manager"])


@router.get("/status")
async def get_service_manager_status(user: User = Depends(require_superadmin)):
    """Return service manager status."""
    return success_response(
        "SERVICE_MANAGER.STATUS",
        await build_service_status_payload("service_manager"),
    )
