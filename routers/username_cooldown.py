"""REST routes for the username cooldown service.

Read-only status surface exposing whether the cooldown registry is
active and a shallow count of reserved usernames. Backed by
`services.username_cooldown`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/username-cooldown", tags=["username_cooldown"])


@router.get("/status")
async def get_username_cooldown_status(user: User = Depends(require_superadmin)):
    """Return username cooldown service health: active flag + reservation count."""
    return success_response(
        "USERNAME_COOLDOWN.STATUS",
        await build_service_status_payload("username_cooldown"),
    )
