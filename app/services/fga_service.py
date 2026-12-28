"""Fine-Grained Authorization (FGA) — Zanzibar-inspired relation tuple store.

Stores and evaluates (object, relation, subject) tuples to answer:
  "Does subject have relation on object?"

Design:
- Tuples live in the fga_tuples table, mapped by the engine's SQL store.
- CHECK and EXPLAIN run through the authorization engine (authz_engine):
  direct tuples, subject-sets, the namespace's model and policies.
- All operations are async.

Commands: FGA.CHECK, FGA.WRITE, FGA.DELETE, FGA.READ, FGA.EXPAND
"""

import logging
from datetime import UTC, datetime

from authz_engine.engine import AuthorizationEngine
from authz_engine.persistence import (
    RelationTuple,
    SqlAlchemyStore,
    _active_clause,
    _decode_cursor,
    _encode_cursor,
)
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import services.fga_changes as changes

logger = logging.getLogger("bastion.fga")


# One table, one model: the engine's SQL store owns the fga_tuples mapping.
FGATuple = RelationTuple


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


async def write_tuple(
    db: AsyncSession,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
    subject_relation: str | None = None,
    namespace: str = "default",
    created_by: str | None = None,
    starts_at: datetime | None = None,
    expires_at: datetime | None = None,
) -> dict:
    """Write a relation tuple. Idempotent on identity: re-writing an existing
    tuple only replaces its time bounds (naive UTC; None means unbounded)."""
    if starts_at and expires_at and expires_at <= starts_at:
        raise ValueError("expires_at must be after starts_at")
    # Check for existing
    stmt = select(FGATuple).where(
        and_(
            FGATuple.namespace == namespace,
            FGATuple.object_type == object_type,
            FGATuple.object_id == object_id,
            FGATuple.relation == relation,
            FGATuple.subject_type == subject_type,
            FGATuple.subject_id == subject_id,
            FGATuple.subject_relation == subject_relation,
        )
    )
    target = changes.tuple_target(object_type, object_id, relation, subject_type,
                                  subject_id, subject_relation)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        existing.starts_at, existing.expires_at = starts_at, expires_at
        await changes.record(db, namespace=namespace, entity="tuple", op="write",
                             target=target, actor=created_by)
        return _tuple_dict(existing)

    t = FGATuple(
        object_type=object_type,
        object_id=object_id,
        relation=relation,
        subject_type=subject_type,
        subject_id=subject_id,
        subject_relation=subject_relation,
        namespace=namespace,
        created_by=created_by,
        starts_at=starts_at,
        expires_at=expires_at,
    )
    try:
        async with db.begin_nested():
            db.add(t)
            await db.flush()
    except IntegrityError:
        # A concurrent writer stored the same tuple first: writes are idempotent.
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing is None:
            raise
        existing.starts_at, existing.expires_at = starts_at, expires_at
        await changes.record(db, namespace=namespace, entity="tuple", op="write",
                             target=target, actor=created_by)
        return _tuple_dict(existing)
    await changes.record(db, namespace=namespace, entity="tuple", op="write",
                         target=target, actor=created_by)
    logger.info("fga.write %s:%s#%s@%s:%s", object_type, object_id, relation, subject_type, subject_id)
    return _tuple_dict(t)


async def delete_tuple(
    db: AsyncSession,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
    subject_relation: str | None = None,
    namespace: str = "default",
    actor: str | None = None,
) -> bool:
    """Delete a specific relation tuple. Returns True if deleted."""
    stmt = delete(FGATuple).where(
        and_(
            FGATuple.namespace == namespace,
            FGATuple.object_type == object_type,
            FGATuple.object_id == object_id,
            FGATuple.relation == relation,
            FGATuple.subject_type == subject_type,
            FGATuple.subject_id == subject_id,
            FGATuple.subject_relation == subject_relation,
        )
    )
    result = await db.execute(stmt)
    deleted = result.rowcount > 0
    if deleted:
        await changes.record(db, namespace=namespace, entity="tuple", op="delete",
                             target=changes.tuple_target(object_type, object_id, relation,
                                                         subject_type, subject_id, subject_relation),
                             actor=actor)
        logger.info("fga.delete %s:%s#%s@%s:%s", object_type, object_id, relation, subject_type, subject_id)
    return deleted


async def read_tuples(
    db: AsyncSession,
    *,
    object_type: str | None = None,
    object_id: str | None = None,
    relation: str | None = None,
    subject_type: str | None = None,
    subject_id: str | None = None,
    namespace: str = "default",
    limit: int = 100,
    cursor: str | None = None,
    include_inactive: bool = False,
) -> tuple[list[dict], str | None]:
    """One page of tuples matching the filters, in stable (created_at, id) order.

    Returns (tuples, next_cursor); next_cursor is None on the last page. Tuples
    outside their time bounds are left out unless ``include_inactive``. A cursor
    that does not decode raises ValueError.
    """
    conditions = [FGATuple.namespace == namespace]
    for column, value in ((FGATuple.object_type, object_type), (FGATuple.object_id, object_id),
                          (FGATuple.relation, relation), (FGATuple.subject_type, subject_type),
                          (FGATuple.subject_id, subject_id)):
        if value:
            conditions.append(column == value)
    if not include_inactive:
        conditions.append(_active_clause(_now()))
    if cursor:
        after = _decode_cursor(cursor)
        if after is None:
            raise ValueError("invalid cursor")
        c_ts, c_id = after
        conditions.append(or_(FGATuple.created_at > c_ts,
                              and_(FGATuple.created_at == c_ts, FGATuple.id > c_id)))
    stmt = (select(FGATuple).where(and_(*conditions))
            .order_by(FGATuple.created_at, FGATuple.id).limit(limit + 1))
    rows = list((await db.execute(stmt)).scalars().all())
    next_cursor = _encode_cursor(rows[limit - 1].created_at, rows[limit - 1].id) if len(rows) > limit else None
    return [_tuple_dict(t) for t in rows[:limit]], next_cursor


async def sweep_expired(db: AsyncSession, *, actor: str | None = None) -> int:
    """Delete tuples whose expiry has passed, logging one change per namespace.
    Reads already ignore them; this only reclaims the rows. The caller commits."""
    expired = and_(FGATuple.expires_at.is_not(None), FGATuple.expires_at <= _now())
    counts = (await db.execute(
        select(FGATuple.namespace, func.count()).where(expired).group_by(FGATuple.namespace)
    )).all()
    if not counts:
        return 0
    result = await db.execute(delete(FGATuple).where(expired))
    for namespace, n in counts:
        await changes.record(db, namespace=namespace, entity="tuple", op="sweep",
                             target=f"{n} expired", actor=actor)
    return result.rowcount or 0


class _CallerSession:
    """Lends the caller's session to the engine's store, for reads only.

    The store opens a session per call through its factory; giving it the
    request's session keeps an evaluation inside the caller's transaction and
    never commits or closes it.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    def __call__(self) -> "_CallerSession":
        return self

    async def __aenter__(self) -> AsyncSession:
        return self._db

    async def __aexit__(self, *exc) -> bool:
        return False


def store_for(db: AsyncSession) -> SqlAlchemyStore:
    """The engine's store, reading through ``db``. Writes must pass ``session=db``."""
    return SqlAlchemyStore(_CallerSession(db))


MAX_DEPTH = 25  # a hard ceiling on graph walks, whatever a caller asks for


def engine_for(db: AsyncSession, *, max_depth: int = 5) -> AuthorizationEngine:
    """An authorization engine that reads through ``db``."""
    return AuthorizationEngine(store_for(db), max_depth=max(0, min(int(max_depth), MAX_DEPTH)))


async def check(
    db: AsyncSession,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
    namespace: str = "default",
    max_depth: int = 5,
) -> bool:
    """Check if subject has relation on object, through the authorization engine.

    Follows subject-sets (e.g. group#member) up to ``max_depth`` hops, applies
    the namespace's model and policies when it has them, and ignores tuples
    outside their time bounds.
    """
    decision = await engine_for(db, max_depth=max_depth).check(
        subject=f"{subject_type}:{subject_id}",
        action=relation,
        resource=f"{object_type}:{object_id}",
        namespace=namespace,
    )
    return decision.allowed


async def expand(
    db: AsyncSession,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    namespace: str = "default",
    limit: int = 1000,
) -> list[dict]:
    """Return the subjects that currently hold the relation on the object (direct tuples)."""
    stmt = select(FGATuple).where(
        and_(
            FGATuple.namespace == namespace,
            FGATuple.object_type == object_type,
            FGATuple.object_id == object_id,
            FGATuple.relation == relation,
            _active_clause(_now()),
        )
    ).limit(limit)
    result = await db.execute(stmt)
    return [_tuple_dict(t) for t in result.scalars().all()]


async def may_check_subject(db: AsyncSession, user, subject_type: str, subject_id: str) -> bool:
    """Any signed-in user may check their own access; checking someone else's
    needs a global sys.admin grant (it would otherwise map the whole graph)."""
    if subject_type == "user" and subject_id == str(user.id):
        return True
    if user.is_superadmin:
        return True
    from services.permission import check_permission
    return await check_permission(db, user.id, "sys.admin")


def _tuple_dict(t: FGATuple) -> dict:
    return {
        "id": t.id,
        "namespace": t.namespace,
        "object": f"{t.object_type}:{t.object_id}",
        "relation": t.relation,
        "subject": (
            f"{t.subject_type}:{t.subject_id}#{t.subject_relation}"
            if t.subject_relation else
            f"{t.subject_type}:{t.subject_id}"
        ),
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "created_by": t.created_by,
        "starts_at": t.starts_at.isoformat() if t.starts_at else None,
        "expires_at": t.expires_at.isoformat() if t.expires_at else None,
    }
