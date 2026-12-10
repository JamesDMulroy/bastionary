"""REST routes for the fine-grained authorization service.

Sprint follow-up #15 — thin read-only status surface backed by
`services.fga_service` (relationship-based authorization with tuple
storage and check/expand evaluation).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/fga-service", tags=["fga_service"])


@router.get("/status")
async def get_fga_service_status(user: User = Depends(require_superadmin)):
    """Return FGA service status."""
    return success_response(
        "FGA_SERVICE.STATUS",
        await build_service_status_payload("fga_service"),
    )
