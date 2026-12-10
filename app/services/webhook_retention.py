"""Webhook event log retention — auto-purge old delivery records.

Implements the [MISSING] "Webhook event log retention policy" feature.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.webhook import WebhookDelivery, WebhookDeadLetter

# Default retention: 30 days for successful deliveries, 90 days for dead letters
DEFAULT_DELIVERY_RETENTION_DAYS = 30
DEFAULT_DEAD_LETTER_RETENTION_DAYS = 90


async def purge_old_deliveries(db: AsyncSession,
                                max_age_days: int = DEFAULT_DELIVERY_RETENTION_DAYS) -> dict:
    """Delete webhook delivery records older than max_age_days.

    Only purges successful deliveries. Failed deliveries in the dead letter queue
    have their own retention policy.
    """
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=max_age_days)

    result = await db.execute(
        select(WebhookDelivery).where(
            WebhookDelivery.created_at < cutoff,
            WebhookDelivery.success == True,
        )
    )
    old = result.scalars().all()
    count = len(old)
    for d in old:
        await db.delete(d)
    await db.flush()

    return {
        "purged": count,
        "cutoff": cutoff.isoformat(),
        "retention_days": max_age_days,
        "type": "deliveries",
    }


async def purge_old_dead_letters(db: AsyncSession,
                                  max_age_days: int = DEFAULT_DEAD_LETTER_RETENTION_DAYS) -> dict:
    """Delete dead letter records older than max_age_days."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=max_age_days)

    result = await db.execute(
        select(WebhookDeadLetter).where(WebhookDeadLetter.created_at < cutoff)
    )
    old = result.scalars().all()
    count = len(old)
    for d in old:
        await db.delete(d)
    await db.flush()

    return {
        "purged": count,
        "cutoff": cutoff.isoformat(),
        "retention_days": max_age_days,
        "type": "dead_letters",
    }


async def purge_all(db: AsyncSession,
                     delivery_days: int = DEFAULT_DELIVERY_RETENTION_DAYS,
                     dead_letter_days: int = DEFAULT_DEAD_LETTER_RETENTION_DAYS) -> dict:
    """Run both purge operations."""
    deliveries = await purge_old_deliveries(db, delivery_days)
    dead_letters = await purge_old_dead_letters(db, dead_letter_days)
    return {
        "deliveries_purged": deliveries["purged"],
        "dead_letters_purged": dead_letters["purged"],
        "delivery_retention_days": delivery_days,
        "dead_letter_retention_days": dead_letter_days,
    }


async def get_retention_stats(db: AsyncSession) -> dict:
    """Get statistics about webhook delivery records for retention planning."""
    total_deliveries = (await db.execute(
        select(func.count(WebhookDelivery.id))
    )).scalar() or 0

    successful_deliveries = (await db.execute(
        select(func.count(WebhookDelivery.id)).where(WebhookDelivery.success == True)
    )).scalar() or 0

    total_dead_letters = (await db.execute(
        select(func.count(WebhookDeadLetter.id))
    )).scalar() or 0

    oldest_delivery = (await db.execute(
        select(func.min(WebhookDelivery.created_at))
    )).scalar()

    oldest_dead_letter = (await db.execute(
        select(func.min(WebhookDeadLetter.created_at))
    )).scalar()

    return {
        "total_deliveries": total_deliveries,
        "successful_deliveries": successful_deliveries,
        "failed_deliveries": total_deliveries - successful_deliveries,
        "total_dead_letters": total_dead_letters,
        "oldest_delivery": oldest_delivery.isoformat() if oldest_delivery else None,
        "oldest_dead_letter": oldest_dead_letter.isoformat() if oldest_dead_letter else None,
    }
