"""REST routes for the user service.

Sprint follow-up #17 — thin read-only status surface backed by
`services.user` (low-level user CRUD backing the users router).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/user-service", tags=["user_service"])


@router.get("/status")
async def get_user_service_status(user: User = Depends(require_superadmin)):
    """Return user service status."""
    return success_response(
        "USER_SERVICE.STATUS",
        await build_service_status_payload("user"),
    )
