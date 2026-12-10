"""REST routes for the push notifications service.

Sprint follow-up #19 — thin read-only status surface backed by
`services.push_notifications` (device registration and push dispatch).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/push-notifications-service", tags=["push_notifications_service"])


@router.get("/status")
async def get_push_notifications_service_status(user: User = Depends(require_superadmin)):
    """Return push notifications service status."""
    return success_response(
        "PUSH_NOTIFICATIONS_SERVICE.STATUS",
        await build_service_status_payload("push_notifications"),
    )
