"""REST routes for the license transfer service.

Sprint follow-up #9 — thin read-only status surface backed by
`services.license_transfer` (machine-to-machine license seat transfers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/license-transfer", tags=["license_transfer"])


@router.get("/status")
async def get_license_transfer_status(user: User = Depends(require_superadmin)):
    """Return license transfer service status."""
    return success_response(
        "LICENSE_TRANSFER.STATUS",
        await build_service_status_payload("license_transfer"),
    )
