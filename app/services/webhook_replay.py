"""Webhook replay service — replay failed webhooks from dead letter queue."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from models.webhook import WebhookDelivery, WebhookDeadLetter
from utils.errors import ValidationError

logger = logging.getLogger("bastion.webhook_replay")


async def list_dead_letters(
    db: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    endpoint_id: int | None = None,
) -> list[dict]:
    """List failed webhook deliveries in the dead letter queue."""
    query = select(WebhookDeadLetter).order_by(desc(WebhookDeadLetter.created_at))

    if endpoint_id:
        query = query.where(WebhookDeadLetter.endpoint_id == endpoint_id)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    entries = result.scalars().all()

    return [
        {
            "id": entry.id,
            "endpoint_id": entry.endpoint_id,
            "event_type": entry.event_type,
            "payload": entry.payload,
            "last_status_code": entry.last_status_code,
            "error_message": entry.error_message,
            "attempts": entry.attempts,
            "created_at": entry.created_at.isoformat() if entry.created_at else None,
        }
        for entry in entries
    ]


async def replay_webhook(
    db: AsyncSession,
    dead_letter_id: int,
) -> dict:
    """Replay a single failed webhook from the dead letter queue.

    Moves the dead letter back to the delivery queue for retry.
    """
    result = await db.execute(
        select(WebhookDeadLetter).where(WebhookDeadLetter.id == dead_letter_id)
    )
    dead_letter = result.scalar_one_or_none()

    if not dead_letter:
        raise ValidationError(f"Dead letter {dead_letter_id} not found")

    # Create a new delivery attempt from the dead letter
    delivery = WebhookDelivery(
        endpoint_id=dead_letter.endpoint_id,
        event_type=dead_letter.event_type,
        payload=dead_letter.payload,
        status="pending",
        attempts=0,
    )
    db.add(delivery)

    # Remove from dead letter queue
    await db.delete(dead_letter)
    await db.flush()

    logger.info(f"Replayed dead letter {dead_letter_id} as new delivery")

    return {
        "replayed": True,
        "dead_letter_id": dead_letter_id,
        "new_delivery_id": delivery.id,
    }


async def replay_all_for_endpoint(
    db: AsyncSession,
    endpoint_id: int,
) -> dict:
    """Replay all dead letters for a specific endpoint."""
    result = await db.execute(
        select(WebhookDeadLetter).where(WebhookDeadLetter.endpoint_id == endpoint_id)
    )
    dead_letters = result.scalars().all()

    replayed = 0
    for dl in dead_letters:
        delivery = WebhookDelivery(
            endpoint_id=dl.endpoint_id,
            event_type=dl.event_type,
            payload=dl.payload,
            status="pending",
            attempts=0,
        )
        db.add(delivery)
        await db.delete(dl)
        replayed += 1

    await db.flush()

    return {
        "replayed": replayed,
        "endpoint_id": endpoint_id,
    }


async def purge_dead_letters(
    db: AsyncSession,
    endpoint_id: int | None = None,
) -> dict:
    """Purge dead letter queue (all or per-endpoint)."""
    query = select(WebhookDeadLetter)
    if endpoint_id:
        query = query.where(WebhookDeadLetter.endpoint_id == endpoint_id)

    result = await db.execute(query)
    entries = result.scalars().all()

    count = 0
    for entry in entries:
        await db.delete(entry)
        count += 1

    await db.flush()

    return {"purged": count}
