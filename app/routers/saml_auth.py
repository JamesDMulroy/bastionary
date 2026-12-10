"""REST routes for the SAML authentication service.

Sprint follow-up #17 — thin read-only status surface backed by
`services.saml_auth` (SP-side SAML authentication flow handler).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/saml-auth-service", tags=["saml_auth_service"])


@router.get("/status")
async def get_saml_auth_status(user: User = Depends(require_superadmin)):
    """Return SAML auth service status."""
    return success_response(
        "SAML_AUTH_SERVICE.STATUS",
        await build_service_status_payload("saml_auth"),
    )
