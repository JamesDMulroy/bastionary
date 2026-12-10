"""REST routes for the config manager service.

Sprint follow-up #14 - thin read-only status surface backed by
`services.config_manager` (runtime config get/set/list helpers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/config-manager", tags=["config_manager"])


@router.get("/status")
async def get_config_manager_status(user: User = Depends(require_superadmin)):
    """Return config manager status."""
    return success_response(
        "CONFIG_MANAGER.STATUS",
        await build_service_status_payload("config_manager"),
    )
