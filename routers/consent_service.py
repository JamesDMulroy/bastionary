"""REST routes for the consent service.

Sprint follow-up #17 — thin read-only status surface backed by
`services.consent` (user consent ledger and revocation tracking).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/consent-service", tags=["consent_service"])


@router.get("/status")
async def get_consent_service_status(user: User = Depends(require_superadmin)):
    """Return consent service status."""
    return success_response(
        "CONSENT_SERVICE.STATUS",
        await build_service_status_payload("consent"),
    )
