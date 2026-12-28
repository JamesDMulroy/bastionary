"""Thin status router for the webhook_idempotency service."""

from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

from routers._service_status import build_service_status_payload

router = APIRouter(prefix="/webhook_idempotency", tags=["webhook_idempotency"])


@router.get("/status")
async def webhook_idempotency_status(user: User = Depends(require_superadmin)):
    """Return service status stub for webhook_idempotency."""
    return success_response(
        "WEBHOOK_IDEMPOTENCY.STATUS",
        await build_service_status_payload("webhook_idempotency"),
    )
