"""REST routes for the session manager service.

Sprint follow-up #10 — thin read-only status surface backed by
`services.session_manager` (legacy compat shim delegating to
session_service and trusted_devices for back-compat call-sites).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/session-manager", tags=["session_manager"])


@router.get("/status")
async def get_session_manager_status(user: User = Depends(require_superadmin)):
    """Return session manager service status."""
    return success_response(
        "SESSION_MANAGER.STATUS",
        await build_service_status_payload("session_manager"),
    )
