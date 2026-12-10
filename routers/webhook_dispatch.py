"""REST routes for the webhook dispatch service.

Read-only status surface exposing whether the outbound webhook dispatcher
is active and shallow counters for delivered/failed dispatches. Backed by
`services.webhook_dispatch`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/webhook-dispatch", tags=["webhook_dispatch"])


@router.get("/status")
async def get_webhook_dispatch_status(user: User = Depends(require_superadmin)):
    """Return webhook dispatch service health: active flag + dispatch counters."""
    return success_response(
        "WEBHOOK_DISPATCH.STATUS",
        await build_service_status_payload("webhook_dispatch"),
    )
