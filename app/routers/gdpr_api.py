"""REST routes for the GDPR service.

Sprint follow-up #18 — thin read-only status surface backed by
`services.gdpr` (data subject access / erasure / portability requests).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/gdpr-service", tags=["gdpr_service"])


@router.get("/status")
async def get_gdpr_status(user: User = Depends(require_superadmin)):
    """Return GDPR service status."""
    return success_response(
        "GDPR_SERVICE.STATUS",
        await build_service_status_payload("gdpr"),
    )
