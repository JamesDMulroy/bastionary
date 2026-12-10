"""REST routes for the OIDC provider service.

Sprint follow-up #11 — thin read-only status surface backed by
`services.oidc_provider` (Authorization Code flow per OpenID Connect
Core 1.0; RS256/ES256/EdDSA signing; refresh token rotation).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/oidc-provider", tags=["oidc_provider"])


@router.get("/status")
async def get_oidc_provider_status(user: User = Depends(require_superadmin)):
    """Return OIDC provider service status."""
    return success_response(
        "OIDC_PROVIDER.STATUS",
        await build_service_status_payload("oidc_provider"),
    )
