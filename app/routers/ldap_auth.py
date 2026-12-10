"""REST routes for the LDAP authentication service.

Sprint follow-up #15 — thin read-only status surface backed by
`services.ldap_auth` (LDAP/Active Directory bind and user lookup
for enterprise directory authentication).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/ldap-auth", tags=["ldap_auth"])


@router.get("/status")
async def get_ldap_auth_status(user: User = Depends(require_superadmin)):
    """Return LDAP auth service status."""
    return success_response(
        "LDAP_AUTH.STATUS",
        await build_service_status_payload("ldap_auth"),
    )
