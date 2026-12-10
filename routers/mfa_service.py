"""REST routes for the mfa service.

Sprint follow-up #13 — thin read-only status surface backed by
`services.mfa_service` (multi-factor authentication operations).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/mfa-service", tags=["mfa_service"])


@router.get("/status")
async def get_mfa_service_status(user: User = Depends(require_superadmin)):
    """Return mfa service status."""
    return success_response(
        "MFA_SERVICE.STATUS",
        await build_service_status_payload("mfa_service"),
    )
