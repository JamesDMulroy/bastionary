"""DB-backed Idempotency-Key replay store for POST /execute.

Replaces the per-worker in-memory dict so an Idempotency-Key retry replays the
stored response even when it lands on a different gunicorn worker. Only mutating
commands with a supplied key are stored (by the caller); storage is success-only.
Entries older than the TTL are ignored on read (no deletion required).
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models.execute_idempotency_key import ExecuteIdempotencyKey

logger = logging.getLogger("bastion.idempotency")

IDEMPOTENCY_TTL_SECONDS = 24 * 60 * 60


def _naive_utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def idempotency_get(db: AsyncSession, key: str, scope: str, command: str) -> dict | None:
    result = await db.execute(
        select(ExecuteIdempotencyKey).where(
            ExecuteIdempotencyKey.idempotency_key == key,
            ExecuteIdempotencyKey.scope == scope,
            ExecuteIdempotencyKey.command == command,
        )
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        return None
    created = entry.created_at
    if created is not None:
        if _naive_utc_now() - created > timedelta(seconds=IDEMPOTENCY_TTL_SECONDS):
            return None
    return entry.response_json


async def idempotency_store(db: AsyncSession, key: str, scope: str, command: str, response: dict) -> None:
    entry = ExecuteIdempotencyKey(
        idempotency_key=key,
        scope=scope,
        command=command,
        response_json=response,
    )
    try:
        async with db.begin_nested():
            db.add(entry)
            await db.flush()
    except IntegrityError:
        logger.debug(
            "idempotency duplicate store key=%s scope=%s command=%s",
            key, scope, command,
        )
        return
