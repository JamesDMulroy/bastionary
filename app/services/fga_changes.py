"""FGA change feed and consistency tokens.

Every change to the authorization graph (tuple write or delete, expiry sweep,
model store or rollback) appends one row to ``fga_change_events`` inside the
same transaction as the change itself, so the feed never shows a change that
rolled back.

A consistency token is the opaque form of a feed position. Writes return the
token for the state they produced; checks return the token of the state they
read. Checks always read the database directly (there is no decision cache),
so every check is at least as fresh as any token a client holds: a token passed
to a check is accepted and needs no wait. A malformed token decodes to None,
which means "no freshness demand", so it can never force a stale read.
"""

from __future__ import annotations

import base64
import binascii
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from authz_engine.persistence import ChangeEvent

TOKEN_PREFIX = "bct_"
ENTITIES = ("tuple", "model")
RETENTION_DAYS = 30


def encode_token(seq: int) -> str:
    raw = str(int(seq)).encode("ascii")
    return TOKEN_PREFIX + base64.urlsafe_b64encode(raw).decode("ascii")


def decode_token(token: str | None) -> int | None:
    if not token or not isinstance(token, str) or not token.startswith(TOKEN_PREFIX):
        return None
    try:
        value = int(base64.urlsafe_b64decode(token[len(TOKEN_PREFIX):].encode("ascii")).decode("ascii"))
    except (ValueError, binascii.Error, UnicodeDecodeError):
        return None
    return value if value >= 0 else None


def tuple_target(object_type: str, object_id: str, relation: str, subject_type: str,
                 subject_id: str, subject_relation: str | None = None) -> str:
    subject = f"{subject_type}:{subject_id}" + (f"#{subject_relation}" if subject_relation else "")
    return f"{object_type}:{object_id}#{relation}@{subject}"[:512]


async def record(db: AsyncSession, *, namespace: str, entity: str, op: str,
                 target: str | None = None, actor: str | None = None) -> int:
    """Append one change in the caller's transaction; returns its seq."""
    event = ChangeEvent(namespace=namespace, entity=entity, op=op,
                        target=target[:512] if target else None, actor=actor)
    db.add(event)
    await db.flush()
    return int(event.seq)


async def current_seq(db: AsyncSession) -> int:
    value = (await db.execute(select(func.max(ChangeEvent.seq)))).scalar()
    return int(value) if value is not None else 0


async def current_token(db: AsyncSession) -> str:
    return encode_token(await current_seq(db))


async def changes_since(db: AsyncSession, *, since: int = 0, namespace: str | None = None,
                        entity: str | None = None, limit: int = 100) -> tuple[list[dict], str]:
    """Changes after ``since``, oldest first. The returned token resumes after
    the last change listed, or stays at ``since`` when nothing is new."""
    stmt = select(ChangeEvent).where(ChangeEvent.seq > since)
    if namespace is not None:
        stmt = stmt.where(ChangeEvent.namespace == namespace)
    if entity is not None:
        stmt = stmt.where(ChangeEvent.entity == entity)
    rows = (await db.execute(stmt.order_by(ChangeEvent.seq).limit(limit))).scalars().all()
    events = [{
        "token": encode_token(r.seq), "ts": r.ts.isoformat() if r.ts else None,
        "namespace": r.namespace, "entity": r.entity, "op": r.op,
        "target": r.target, "actor": r.actor,
    } for r in rows]
    return events, encode_token(rows[-1].seq if rows else since)


async def page(db: AsyncSession, *, since: str | None = None, namespace: str | None = None,
               entity: str | None = None, limit: int = 100) -> dict:
    """One page of the feed for a token; an unreadable token is a ValueError
    (a reader must not silently restart from the beginning)."""
    start = 0
    if since:
        start = decode_token(since)
        if start is None:
            raise ValueError("invalid consistency token")
    events, next_token = await changes_since(db, since=start, namespace=namespace,
                                             entity=entity, limit=limit)
    return {"changes": events, "next_token": next_token}


async def prune(db: AsyncSession, *, days: int = RETENTION_DAYS) -> int:
    """Drop changes older than the retention window, always keeping the newest
    one so the current token never moves backwards. The caller commits."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    newest = await current_seq(db)
    result = await db.execute(delete(ChangeEvent).where(
        ChangeEvent.ts < cutoff, ChangeEvent.seq < newest))
    return result.rowcount or 0
