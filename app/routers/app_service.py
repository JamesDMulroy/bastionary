"""REST routes for the app service.

Sprint follow-up #20 — thin read-only status surface backed by
`services.app` (app registration, install/uninstall, API key rotation).
Uses `_service` suffix to avoid collision with the existing `apps` router.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/app-service", tags=["app_service"])


@router.get("/status")
async def get_app_service_status(user: User = Depends(require_superadmin)):
    """Return app service status."""
    return success_response(
        "APP_SERVICE.STATUS",
        await build_service_status_payload("app"),
    )
