"""Fine-Grained Authorization (FGA) — Zanzibar-inspired relation tuple store.

Stores and evaluates (object, relation, subject) tuples to answer:
  "Does subject have relation on object?"

Design:
- Tuples stored in DB as JSON in a dedicated FGATuple table.
- CHECK supports direct tuples and one level of subject-set expansion
  (e.g. subject = "group:admins#member" expands to all members of that group).
- All operations are async.

Commands: FGA.CHECK, FGA.WRITE, FGA.DELETE, FGA.READ, FGA.EXPAND
"""

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Index, select, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base

logger = logging.getLogger("bastion.fga")


class FGATuple(Base):
    """Relation tuple: (object_type:object_id, relation, subject_type:subject_id[#sub_relation])."""

    __tablename__ = "fga_tuples"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    object_type = Column(String(128), nullable=False, index=True)
    object_id = Column(String(256), nullable=False, index=True)
    relation = Column(String(128), nullable=False, index=True)
    # subject may be "user:abc123" or "group:admins#member" (userset)
    subject_type = Column(String(128), nullable=False)
    subject_id = Column(String(256), nullable=False)
    subject_relation = Column(String(128), nullable=True)  # for usersets
    namespace = Column(String(128), nullable=False, default="default")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    created_by = Column(String(36), nullable=True)

    __table_args__ = (
        Index("ix_fga_lookup",
              "namespace", "object_type", "object_id", "relation",
              "subject_type", "subject_id"),
    )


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
    db.add(t)
    await db.flush()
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
    """Check if subject has relation on object.

    Expands subject-sets one level deep (e.g. group#member expansions).
    """
    return await _check_recursive(
        db,
        object_type=object_type,
        object_id=object_id,
        relation=relation,
        subject_type=subject_type,
        subject_id=subject_id,
        namespace=namespace,
        depth=0,
        max_depth=max_depth,
        visited=set(),
    )


async def _check_recursive(
    db: AsyncSession, *, object_type, object_id, relation, subject_type,
    subject_id, namespace, depth, max_depth, visited,
) -> bool:
    if depth > max_depth:
        return False

    key = (object_type, object_id, relation, subject_type, subject_id)
    if key in visited:
        return False
    visited.add(key)

    # Direct check
    stmt = select(FGATuple).where(
        and_(
            FGATuple.namespace == namespace,
            FGATuple.object_type == object_type,
            FGATuple.object_id == object_id,
            FGATuple.relation == relation,
            FGATuple.subject_type == subject_type,
            FGATuple.subject_id == subject_id,
            FGATuple.subject_relation.is_(None),
        )
    )
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        return True

    # Subject-set expansion: find tuples where subject is a userset
    # e.g. (doc:readme, viewer, group:admins#member)
    stmt2 = select(FGATuple).where(
        and_(
            FGATuple.namespace == namespace,
            FGATuple.object_type == object_type,
            FGATuple.object_id == object_id,
            FGATuple.relation == relation,
            FGATuple.subject_relation.isnot(None),
        )
    )
    result2 = await db.execute(stmt2)
    for userset_tuple in result2.scalars().all():
        # Check if our subject is a member of the userset group via sub_relation
        is_member = await _check_recursive(
            db,
            object_type=userset_tuple.subject_type,
            object_id=userset_tuple.subject_id,
            relation=userset_tuple.subject_relation,
            subject_type=subject_type,
            subject_id=subject_id,
            namespace=namespace,
            depth=depth + 1,
            max_depth=max_depth,
            visited=visited,
        )
        if is_member:
            return True

    return False


async def expand(
    db: AsyncSession,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    namespace: str = "default",
) -> list[dict]:
    """Return all subjects that have the given relation on the object."""
    stmt = select(FGATuple).where(
        and_(
            FGATuple.namespace == namespace,
            FGATuple.object_type == object_type,
            FGATuple.object_id == object_id,
            FGATuple.relation == relation,
        )
    )
    result = await db.execute(stmt)
    return [_tuple_dict(t) for t in result.scalars().all()]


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
