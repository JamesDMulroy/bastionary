"""Webhook retention routes — purge old delivery records."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.webhook_retention as retention_svc

router = APIRouter(prefix="/webhooks/retention", tags=["webhooks", "admin"])


@router.post("/purge")
async def purge_webhook_logs(
    delivery_days: int = Query(30, description="Max age for delivery records (days)"),
    dead_letter_days: int = Query(90, description="Max age for dead letter records (days)"),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Purge old webhook delivery records and dead letters."""
    try:
        result = await retention_svc.purge_all(db, delivery_days, dead_letter_days)
        return success_response("WEBHOOK.PURGE", result)
    except BastionError as e:
        return error_response("WEBHOOK.PURGE", e.code, e.message)


@router.get("/stats")
async def retention_stats(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get webhook delivery record statistics."""
    try:
        result = await retention_svc.get_retention_stats(db)
        return success_response("WEBHOOK.RETENTION_STATS", result)
    except BastionError as e:
        return error_response("WEBHOOK.RETENTION_STATS", e.code, e.message)
