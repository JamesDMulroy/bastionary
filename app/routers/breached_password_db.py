"""REST routes for the breached password database service.

Read-only status surface for the local breached password database
(distinct from the network-backed haveibeenpwned check). Backed by
`services.breached_password_db`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/breached-password-db", tags=["breached_password_db"])


@router.get("/status")
async def get_breached_password_db_status(user: User = Depends(require_superadmin)):
    """Return breached password DB service health: active flag + counters."""
    return success_response(
        "BREACHED_PASSWORD_DB.STATUS",
        await build_service_status_payload("breached_password_db"),
    )
