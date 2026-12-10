"""REST routes for the webauthn service.

Sprint follow-up #13 — thin read-only status surface backed by
`services.webauthn_service` (WebAuthn / passkey operations).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/webauthn-service", tags=["webauthn_service"])


@router.get("/status")
async def get_webauthn_service_status(user: User = Depends(require_superadmin)):
    """Return webauthn service status."""
    return success_response(
        "WEBAUTHN_SERVICE.STATUS",
        await build_service_status_payload("webauthn_service"),
    )
