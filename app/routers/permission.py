"""REST routes for the permission service.

Sprint follow-up #16 — thin read-only status surface backed by
`services.permission` (low-level grant evaluation backing the
permissions router and policy engine).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/permission-service", tags=["permission_service"])


@router.get("/status")
async def get_permission_status(user: User = Depends(require_superadmin)):
    """Return permission service status."""
    return success_response(
        "PERMISSION_SERVICE.STATUS",
        await build_service_status_payload("permission"),
    )
