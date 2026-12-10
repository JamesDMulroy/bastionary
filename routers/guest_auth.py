"""REST routes for the guest_auth service.

Sprint follow-up #16 — thin read-only status surface backed by
`services.guest_auth` (anonymous-session token issuance and upgrade
primitives separate from the guest-conversion router).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/guest-auth-service", tags=["guest_auth_service"])


@router.get("/status")
async def get_guest_auth_status(user: User = Depends(require_superadmin)):
    """Return guest_auth service status."""
    return success_response(
        "GUEST_AUTH_SERVICE.STATUS",
        await build_service_status_payload("guest_auth"),
    )
