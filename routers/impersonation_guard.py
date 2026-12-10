"""REST routes for the impersonation guard service.

Sprint follow-up #9 — thin read-only status surface backed by
`services.impersonation_guard` (policy-side guard distinct from the
impersonation session router).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/impersonation-guard", tags=["impersonation_guard"])


@router.get("/status")
async def get_impersonation_guard_status(user: User = Depends(require_superadmin)):
    """Return impersonation guard service status."""
    return success_response(
        "IMPERSONATION_GUARD.STATUS",
        await build_service_status_payload("impersonation_guard"),
    )
