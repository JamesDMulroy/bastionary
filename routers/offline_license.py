"""REST routes for the offline license service.

Sprint follow-up #10 — thin read-only status surface backed by
`services.offline_license` (RSA-PSS SHA-256 signed license bundles
for client-side verification without a network round-trip).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/offline-license", tags=["offline_license"])


@router.get("/status")
async def get_offline_license_status(user: User = Depends(require_superadmin)):
    """Return offline license service status."""
    return success_response(
        "OFFLINE_LICENSE.STATUS",
        await build_service_status_payload("offline_license"),
    )
