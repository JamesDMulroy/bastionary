"""REST routes for the M2M (machine-to-machine) auth service.

Sprint follow-up #12 — thin read-only status surface backed by
`services.m2m_service` (client-credentials flow for service accounts).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/m2m-service", tags=["m2m_service"])


@router.get("/status")
async def get_m2m_service_status(user: User = Depends(require_superadmin)):
    """Return M2M service status."""
    return success_response(
        "M2M_SERVICE.STATUS",
        await build_service_status_payload("m2m_service"),
    )
