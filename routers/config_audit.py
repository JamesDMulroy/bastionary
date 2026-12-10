"""REST routes for the config audit service.

Read-only status surface exposing whether configuration auditing is
active and shallow counters for tracked config mutations. Backed by
`services.config_audit`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/config-audit", tags=["config_audit"])


@router.get("/status")
async def get_config_audit_status(user: User = Depends(require_superadmin)):
    """Return config audit service health: active flag + change counters."""
    return success_response(
        "CONFIG_AUDIT.STATUS",
        await build_service_status_payload("config_audit"),
    )
