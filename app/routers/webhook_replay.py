"""Webhook replay routes — manage dead letter queue and replay failed webhooks."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from middleware.auth import require_user as require_auth
from utils.errors import BastionError, error_response, success_response
import services.webhook_replay as replay_svc

router = APIRouter(prefix="/webhooks/dead-letters", tags=["webhooks"])


@router.get("/")
async def list_dead_letters(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    endpoint_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_auth),
):
    """List failed webhook deliveries in the dead letter queue."""
    try:
        entries = await replay_svc.list_dead_letters(db, limit, offset, endpoint_id)
        return success_response("WEBHOOK.DEAD_LETTERS", {
            "entries": entries,
            "count": len(entries),
        })
    except BastionError as e:
        return error_response("WEBHOOK.DEAD_LETTERS", e.code, e.message)


@router.post("/{dead_letter_id}/replay")
async def replay_webhook(
    dead_letter_id: int,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_auth),
):
    """Replay a single failed webhook from the dead letter queue."""
    try:
        result = await replay_svc.replay_webhook(db, dead_letter_id)
        await db.commit()
        return success_response("WEBHOOK.REPLAY", result)
    except BastionError as e:
        return error_response("WEBHOOK.REPLAY", e.code, e.message)


@router.post("/replay-all/{endpoint_id}")
async def replay_all_for_endpoint(
    endpoint_id: int,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_auth),
):
    """Replay all dead letters for a specific endpoint."""
    try:
        result = await replay_svc.replay_all_for_endpoint(db, endpoint_id)
        await db.commit()
        return success_response("WEBHOOK.REPLAY_ALL", result)
    except BastionError as e:
        return error_response("WEBHOOK.REPLAY_ALL", e.code, e.message)


@router.delete("/purge")
async def purge_dead_letters(
    endpoint_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_auth),
):
    """Purge dead letter queue (all or for a specific endpoint)."""
    try:
        result = await replay_svc.purge_dead_letters(db, endpoint_id)
        await db.commit()
        return success_response("WEBHOOK.PURGE", result)
    except BastionError as e:
        return error_response("WEBHOOK.PURGE", e.code, e.message)
