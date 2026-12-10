"""REST routes for the organization service.

Sprint follow-up #16 — thin read-only status surface backed by
`services.organization` (tenant CRUD primitives backing the higher
level organizations API).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/organization-service", tags=["organization_service"])


@router.get("/status")
async def get_organization_status(user: User = Depends(require_superadmin)):
    """Return organization service status."""
    return success_response(
        "ORGANIZATION_SERVICE.STATUS",
        await build_service_status_payload("organization"),
    )
