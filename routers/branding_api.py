"""REST routes for the branding service.

Sprint follow-up #18 — thin read-only status surface backed by
`services.branding` (tenant-scoped login UI branding/themes).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/branding-service", tags=["branding_service"])


@router.get("/status")
async def get_branding_status(user: User = Depends(require_superadmin)):
    """Return branding service status."""
    return success_response(
        "BRANDING_SERVICE.STATUS",
        await build_service_status_payload("branding"),
    )
