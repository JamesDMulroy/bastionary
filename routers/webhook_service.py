"""REST routes for the webhook service.

Sprint follow-up #13 — thin read-only status surface backed by
`services.webhook_service` (webhook delivery and management).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/webhook-service", tags=["webhook_service"])


@router.get("/status")
async def get_webhook_service_status(user: User = Depends(require_superadmin)):
    """Return webhook service status."""
    return success_response(
        "WEBHOOK_SERVICE.STATUS",
        await build_service_status_payload("webhook_service"),
    )
