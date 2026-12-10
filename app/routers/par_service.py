"""REST routes for the PAR (Pushed Authorization Request) service.

Sprint follow-up #12 — thin read-only status surface backed by
`services.par_service` (RFC 9126 pushed authorization requests).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/par-service", tags=["par_service"])


@router.get("/status")
async def get_par_service_status(user: User = Depends(require_superadmin)):
    """Return PAR service status."""
    return success_response(
        "PAR_SERVICE.STATUS",
        await build_service_status_payload("par_service"),
    )
