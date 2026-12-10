"""REST routes for the home realm service.

Sprint follow-up #19 — thin read-only status surface backed by
`services.home_realm` (email-domain → IdP discovery for SSO routing).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/home-realm-service", tags=["home_realm_service"])


@router.get("/status")
async def get_home_realm_service_status(user: User = Depends(require_superadmin)):
    """Return home realm service status."""
    return success_response(
        "HOME_REALM_SERVICE.STATUS",
        await build_service_status_payload("home_realm"),
    )
