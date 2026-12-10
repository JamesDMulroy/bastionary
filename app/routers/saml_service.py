"""REST routes for the saml service.

Sprint follow-up #13 — thin read-only status surface backed by
`services.saml_service` (SAML SSO operations).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/saml-service", tags=["saml_service"])


@router.get("/status")
async def get_saml_service_status(user: User = Depends(require_superadmin)):
    """Return saml service status."""
    return success_response(
        "SAML_SERVICE.STATUS",
        await build_service_status_payload("saml_service"),
    )
