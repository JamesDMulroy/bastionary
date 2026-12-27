"""Tenant-scoped Keep synchronization operations."""

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from models.keep import KeepSyncCursor, KeepSyncDelta
from services.keep_names import check_entity_id, check_name, check_tenant_id
from services.keep_storage import KeepError, check_quota


MAX_DELTAS = 500
MAX_PAYLOAD_BYTES = 256 * 1024
# Each stored row costs its ids plus this, so empty deltas still use quota.
ROW_OVERHEAD_BYTES = 64
MAX_CLIENTS_PER_TENANT = 256
# A page stops once its rows pass this many stored bytes; the client pages on.
MAX_PAGE_BYTES = 4 * 1024 * 1024
OPS = ("upsert", "delete")


class KeepBadRequest(KeepError):
    def __init__(self, message):
        super().__init__("BAD_REQUEST", message, 400)


MAX_CLOCK_SKEW = timedelta(days=1)


def parse_client_ts(value) -> datetime:
    if not isinstance(value, str):
        raise KeepBadRequest("client_ts must be timezone-aware ISO 8601")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
        if parsed.tzinfo is None:
            raise ValueError("naive")
        utc = parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        raise KeepBadRequest("client_ts must be timezone-aware ISO 8601")
    # A clock far ahead would win every later conflict for that entity.
    if utc > datetime.now(timezone.utc) + MAX_CLOCK_SKEW:
        raise KeepBadRequest("client_ts is too far in the future")
    return utc.replace(tzinfo=None)


def _bad(index, message):
    raise KeepBadRequest(f"delta {index}: {message}")


def _iso(value):
    if value is None:
        return None
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.isoformat() + "Z"


def _validate_delta(index, item):
    if not isinstance(item, dict):
        _bad(index, "must be an object")
    try:
        delta_id = check_entity_id(item.get("id"), field="id")
        if len(delta_id) > 128:
            _bad(index, "id must be at most 128 characters")
        entity_id = check_entity_id(item.get("entity_id"))
    except Exception as exc:
        _bad(index, str(exc))
    op = item.get("op")
    if op not in OPS:
        _bad(index, "op must be 'upsert' or 'delete'")
    payload = item.get("payload")
    if payload is not None and not isinstance(payload, dict):
        _bad(index, "payload must be an object or null")
    if op == "upsert" and payload is None:
        _bad(index, "upsert requires payload")
    payload_size = 0
    if payload is not None:
        try:
            payload_size = len(json.dumps(payload).encode("utf-8"))
        except (TypeError, ValueError, OverflowError):
            _bad(index, "payload must be JSON serializable")
        if payload_size > MAX_PAYLOAD_BYTES:
            _bad(index, "payload exceeds maximum size")
    try:
        client_ts = parse_client_ts(item.get("client_ts"))
    except KeepBadRequest as exc:
        _bad(index, exc.message)
    return delta_id, entity_id, op, payload, payload_size, client_ts


async def push(db, *, tenant_id, app_name, client_id, deltas: list[dict]) -> dict:
    try:
        check_tenant_id(tenant_id)
        check_name(app_name, field="app")
        client_id = check_entity_id(client_id, field="client_id")
    except Exception as exc:
        raise KeepBadRequest(str(exc))
    if len(client_id) > 128:
        raise KeepBadRequest("client_id must be at most 128 characters")
    if not isinstance(deltas, list) or not 1 <= len(deltas) <= MAX_DELTAS:
        raise KeepBadRequest(f"deltas must contain 1-{MAX_DELTAS} items")

    validated = [
        (d, e, op, p, size + len(d) + len(e) + len(client_id) + ROW_OVERHEAD_BYTES, ts)
        for d, e, op, p, size, ts in (_validate_delta(i, item) for i, item in enumerate(deltas))
    ]
    # Checked for the whole batch, duplicates included, before anything is written.
    await check_quota(db, tenant_id, adding=sum(item[4] for item in validated))
    current = await db.scalar(
        select(KeepSyncCursor).where(
            KeepSyncCursor.tenant_id == tenant_id,
            KeepSyncCursor.app_name == app_name,
            KeepSyncCursor.client_id == client_id,
        )
    )
    if current is None:
        clients = await db.scalar(
            select(func.count()).select_from(KeepSyncCursor).where(KeepSyncCursor.tenant_id == tenant_id)
        )
        if (clients or 0) >= MAX_CLIENTS_PER_TENANT:
            raise KeepBadRequest(f"at most {MAX_CLIENTS_PER_TENANT} sync clients per tenant")
    accepted = duplicates = superseded = 0
    seen = set()
    for delta_id, entity_id, op, payload, payload_size, client_ts in validated:
        if delta_id in seen:
            duplicates += 1
            continue
        seen.add(delta_id)
        existing = await db.scalar(
            select(KeepSyncDelta).where(
                KeepSyncDelta.tenant_id == tenant_id,
                KeepSyncDelta.app_name == app_name,
                KeepSyncDelta.client_id == client_id,
                KeepSyncDelta.client_delta_id == delta_id,
            )
        )
        if existing is not None:
            duplicates += 1
            continue
        winner = await db.scalar(
            select(KeepSyncDelta).where(
                KeepSyncDelta.tenant_id == tenant_id,
                KeepSyncDelta.app_name == app_name,
                KeepSyncDelta.entity_id == entity_id,
                KeepSyncDelta.superseded.is_(False),
            )
        )
        new_key = (client_ts, client_id, delta_id)
        old_key = (winner.client_ts, winner.client_id, winner.client_delta_id) if winner else None
        is_superseded = old_key is not None and new_key <= old_key
        if winner is not None and not is_superseded:
            winner.superseded = True
        row = KeepSyncDelta(
            tenant_id=tenant_id,
            app_name=app_name,
            entity_id=entity_id,
            op=op,
            payload=payload,
            payload_bytes=payload_size,
            client_id=client_id,
            client_delta_id=delta_id,
            client_ts=client_ts,
            superseded=is_superseded,
        )
        db.add(row)
        await db.flush()
        accepted += 1
        superseded += int(is_superseded)

    cursor = int(await db.scalar(
        select(func.max(KeepSyncDelta.id)).where(
            KeepSyncDelta.tenant_id == tenant_id, KeepSyncDelta.app_name == app_name
        )
    ) or 0)
    if current is None:
        db.add(KeepSyncCursor(tenant_id=tenant_id, app_name=app_name, client_id=client_id, cursor=cursor))
    else:
        current.cursor = cursor
    await db.commit()
    return {"cursor": cursor, "accepted": accepted, "duplicates": duplicates, "superseded": superseded}


async def _budgeted(db, query, order, limit):
    """Rows for one page: at most `limit`, and stop after MAX_PAGE_BYTES."""
    sizes = (await db.execute(
        query.with_only_columns(KeepSyncDelta.id, KeepSyncDelta.payload_bytes).order_by(order).limit(limit)
    )).all()
    ids, total = [], 0
    for row_id, size in sizes:
        ids.append(row_id)
        total += size or 0
        if total >= MAX_PAGE_BYTES:
            break
    if not ids:
        return [], False
    rows = list((await db.scalars(
        select(KeepSyncDelta).where(KeepSyncDelta.id.in_(ids)).order_by(order)
    )).all())
    return rows, len(ids) == limit or len(ids) < len(sizes)


async def since(db, *, tenant_id, app_name, cursor: int = 0, limit: int = 100) -> dict:
    try:
        check_tenant_id(tenant_id)
        check_name(app_name, field="app")
    except Exception as exc:
        raise KeepBadRequest(str(exc))
    if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
        raise KeepBadRequest("cursor must be a non-negative integer")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
        raise KeepBadRequest("limit must be between 1 and 1000")
    rows, _ = await _budgeted(db, select(KeepSyncDelta).where(
        KeepSyncDelta.tenant_id == tenant_id,
        KeepSyncDelta.app_name == app_name,
        KeepSyncDelta.id > cursor,
    ), KeepSyncDelta.id, limit)
    return {
        "deltas": [
            {"id": row.id, "entity_id": row.entity_id, "op": row.op, "payload": row.payload,
             "client_id": row.client_id, "client_ts": _iso(row.client_ts),
             "server_ts": _iso(row.server_ts), "superseded": row.superseded}
            for row in rows
        ],
        "next_cursor": rows[-1].id if rows else cursor,
    }


async def state(db, *, tenant_id, app_name, entity_id=None, after=None, limit: int = 500) -> dict:
    """Current winners, in entity_id order, one page at a time."""
    try:
        check_tenant_id(tenant_id)
        check_name(app_name, field="app")
        if entity_id is not None:
            entity_id = check_entity_id(entity_id)
        if after is not None:
            after = check_entity_id(after, field="after")
    except Exception as exc:
        raise KeepBadRequest(str(exc))
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
        raise KeepBadRequest("limit must be between 1 and 1000")
    query = select(KeepSyncDelta).where(
        KeepSyncDelta.tenant_id == tenant_id,
        KeepSyncDelta.app_name == app_name,
        KeepSyncDelta.superseded.is_(False),
    )
    if entity_id is not None:
        query = query.where(KeepSyncDelta.entity_id == entity_id)
    if after is not None:
        query = query.where(KeepSyncDelta.entity_id > after)
    rows, more = await _budgeted(db, query, KeepSyncDelta.entity_id, limit)
    return {
        "entities": [
            {"entity_id": row.entity_id, "op": row.op, "payload": row.payload,
             "client_ts": _iso(row.client_ts), "delta_id": row.client_delta_id}
            for row in rows
        ],
        "next_after": rows[-1].entity_id if more else None,
    }
