"""REST routes for the breached-password detection service.

Read-only health/status surface for the in-process common-password list
plus the HIBP k-anonymity range client. Backed by
`services.breached_password` and `services.breached_password_db`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from services import breached_password as _bp_local
from utils.errors import success_response

router = APIRouter(prefix="/breached-password", tags=["breached_password"])


@router.get("/status")
async def get_breached_password_status(user: User = Depends(require_superadmin)):
    """Return service health + last refresh + total breached passwords cached."""
    payload = await build_service_status_payload("breached_password")
    payload["cached_count"] = len(_bp_local.BREACHED_PASSWORDS)
    payload["last_refresh"] = None

    return success_response(
        "BREACHED_PASSWORD.STATUS.GET",
        payload,
    )
