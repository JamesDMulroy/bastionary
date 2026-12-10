"""Webhook idempotency — prevent duplicate webhook deliveries.

Implements the [MISSING] "Webhook idempotency controls" feature.
Each webhook delivery gets a unique idempotency key. Recipients can
use this key to deduplicate deliveries.
"""

import hashlib
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.webhook import WebhookDelivery


# Max age for idempotency keys (after this, same event can be re-sent)
IDEMPOTENCY_TTL_HOURS = 72


def generate_idempotency_key(endpoint_url: str, event_type: str, payload: str) -> str:
    """Generate a deterministic idempotency key from the delivery parameters.

    Same endpoint + event + payload always produces the same key,
    so retries are automatically deduplicated.
    """
    raw = f"{endpoint_url}:{event_type}:{payload}"
    return hashlib.sha256(raw.encode()).hexdigest()[:64]


async def check_idempotency(db: AsyncSession, key: str) -> dict | None:
    """Check if a delivery with this key already succeeded.

    Returns the delivery record if already delivered, None otherwise.
    """
    result = await db.execute(
        select(WebhookDelivery).where(
            WebhookDelivery.idempotency_key == key,
            WebhookDelivery.delivered == True,
        )
    )
    delivery = result.scalar_one_or_none()
    if not delivery:
        return None

    # Check TTL
    created = delivery.created_at
    if created and created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if created and datetime.now(timezone.utc) - created > timedelta(hours=IDEMPOTENCY_TTL_HOURS):
        return None  # Key expired, allow re-delivery

    return {
        "id": delivery.id,
        "idempotency_key": delivery.idempotency_key,
        "status_code": delivery.status_code,
        "delivered": delivery.delivered,
        "created_at": delivery.created_at.isoformat() if delivery.created_at else None,
    }


async def record_delivery(
    db: AsyncSession,
    key: str,
    endpoint_url: str,
    event_type: str,
    payload_hash: str,
    status_code: int | None,
    delivered: bool,
) -> dict:
    """Record a webhook delivery attempt."""
    result = await db.execute(
        select(WebhookDelivery).where(WebhookDelivery.idempotency_key == key)
    )
    existing = result.scalar_one_or_none()

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if existing:
        existing.attempts += 1
        existing.last_attempt_at = now
        existing.status_code = status_code
        if delivered:
            existing.delivered = True
        await db.flush()
        return {"id": existing.id, "attempts": existing.attempts, "delivered": existing.delivered}

    delivery = WebhookDelivery(
        idempotency_key=key,
        endpoint_url=endpoint_url,
        event_type=event_type,
        payload_hash=payload_hash,
        status_code=status_code,
        delivered=delivered,
        attempts=1,
        last_attempt_at=now,
    )
    db.add(delivery)
    await db.flush()

    return {"id": delivery.id, "attempts": 1, "delivered": delivered}


async def cleanup_old_deliveries(db: AsyncSession, max_age_hours: int = 168) -> int:
    """Delete delivery records older than max_age_hours. Returns count deleted."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=max_age_hours)
    result = await db.execute(
        select(WebhookDelivery).where(WebhookDelivery.created_at < cutoff)
    )
    old = result.scalars().all()
    count = len(old)
    for d in old:
        await db.delete(d)
    await db.flush()
    return count
