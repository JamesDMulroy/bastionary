"""REST routes for the compliance service.

Sprint follow-up #17 — thin read-only status surface backed by
`services.compliance` (regulatory compliance reporting helpers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/compliance-service", tags=["compliance_service"])


@router.get("/status")
async def get_compliance_service_status(user: User = Depends(require_superadmin)):
    """Return compliance service status."""
    return success_response(
        "COMPLIANCE_SERVICE.STATUS",
        await build_service_status_payload("compliance"),
    )
