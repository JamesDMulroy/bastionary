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
from datetime import datetime, timezone

from sqlalchemy import select, delete, and_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from authz_engine.engine import AuthorizationEngine
from authz_engine.persistence import RelationTuple, SqlAlchemyStore, _active_clause

logger = logging.getLogger("bastion.fga")


# One table, one model: the engine's SQL store owns the fga_tuples mapping.
FGATuple = RelationTuple


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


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
) -> dict:
    """Write a relation tuple. Idempotent — silently skips if duplicate exists."""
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
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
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
        return _tuple_dict(existing)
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
    offset: int = 0,
) -> list[dict]:
    """Read tuples matching given filters."""
    conditions = [FGATuple.namespace == namespace]
    if object_type:
        conditions.append(FGATuple.object_type == object_type)
    if object_id:
        conditions.append(FGATuple.object_id == object_id)
    if relation:
        conditions.append(FGATuple.relation == relation)
    if subject_type:
        conditions.append(FGATuple.subject_type == subject_type)
    if subject_id:
        conditions.append(FGATuple.subject_id == subject_id)

    stmt = select(FGATuple).where(and_(*conditions)).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return [_tuple_dict(t) for t in result.scalars().all()]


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
    }
