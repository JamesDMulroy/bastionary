"""REST routes for the organization SSO service.

Sprint follow-up #12 — thin read-only status surface backed by
`services.organization_sso` (per-org SSO configuration & enforcement).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/organization-sso", tags=["organization_sso"])


@router.get("/status")
async def get_organization_sso_status(user: User = Depends(require_superadmin)):
    """Return organization SSO service status."""
    return success_response(
        "ORGANIZATION_SSO.STATUS",
        await build_service_status_payload("organization_sso"),
    )
