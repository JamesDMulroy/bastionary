"""SQLAlchemy async implementation of the :class:`Store` protocol.

This is the production backing store for the Bastionary service. It lifts the
proven relation-tuple schema (object/relation/subject + userset, namespaced,
indexed for the hot CHECK lookup) and adds JSON-backed model and policy tables.

Requires the ``sqlalchemy`` extra. The engine core never imports this module —
it depends only on the Store protocol — so embedders that never persist pay no
SQLAlchemy cost.
"""

from __future__ import annotations

import base64
import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    and_,
    or_,
    select,
    text,
)
from sqlalchemy import delete as sa_delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .model import AuthorizationModel
from .types import Tuple


# Bastionary's declarative base: the engine stores tuples in the app's own
# fga_tuples table, shared with services.fga_service.
from database import Base  # noqa: E402


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class RelationTuple(Base):
    __tablename__ = "fga_tuples"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    namespace = Column(String(128), nullable=False, default="default")
    object_type = Column(String(128), nullable=False)
    object_id = Column(String(256), nullable=False)
    relation = Column(String(128), nullable=False)
    subject_type = Column(String(128), nullable=False)
    subject_id = Column(String(256), nullable=False)
    subject_relation = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=_now)
    created_by = Column(String(36), nullable=True)
    # Optional time-bounding (NULL on both = always active = legacy behavior). These
    # are a STORAGE concern only: they are filtered at read time, BEFORE a ``Tuple``
    # value is constructed (see ``_to_tuple`` — it intentionally drops them), so expiry
    # never enters the engine's identity / dedupe / visited set.
    starts_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    # Opaque per-tuple metadata (e.g. who/why an expiring grant was issued). Carried on
    # the row only; never read by the evaluator. NULL = none.
    metadata_json = Column(Text, nullable=True)

    __table_args__ = (
        Index(
            "ix_fga_lookup",
            "namespace", "object_type", "object_id", "relation",
            "subject_type", "subject_id",
        ),
        # Reverse lookup path: query()/expand by subject (GET /v1/tuples?subject_id=,
        # /v1/expand). Without this, by-subject reads full-scan the namespace.
        Index(
            "ix_fga_tuple_subject",
            "namespace", "subject_type", "subject_id", "relation",
        ),
        # Supports the deterministic pagination order in query() on large tuple sets.
        Index("ix_fga_tuple_page", "namespace", "created_at", "id"),
        UniqueConstraint(
            "namespace", "object_type", "object_id", "relation",
            "subject_type", "subject_id", "subject_relation",
            name="uq_fga_tuple",
        ),
        # NULLs never collide in a unique constraint, so direct tuples (no
        # subject_relation) need their own partial unique index.
        Index(
            "uq_fga_tuple_direct",
            "namespace", "object_type", "object_id", "relation",
            "subject_type", "subject_id",
            unique=True,
            postgresql_where=text("subject_relation IS NULL"),
            sqlite_where=text("subject_relation IS NULL"),
        ),
    )


class StoredModel(Base):
    __tablename__ = "fga_models"

    namespace = Column(String(128), primary_key=True)
    model_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=_now, onupdate=_now)


class StoredPolicy(Base):
    __tablename__ = "fga_policies"

    id = Column(String(128), primary_key=True)
    namespace = Column(String(128), primary_key=True)
    policy_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=_now, onupdate=_now)


class ModelVersion(Base):
    """One immutable row per stored model change (put or rollback)."""

    __tablename__ = "fga_model_versions"

    seq = Column(Integer, primary_key=True, autoincrement=True)
    namespace = Column(String(128), nullable=False, index=True)
    dsl_text = Column(Text, nullable=False)
    model_json = Column(Text, nullable=False)
    created_by = Column(String(36), nullable=True)
    notes = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=_now, nullable=False, index=True)


class ChangeEvent(Base):
    """Append-only feed of graph changes (tuple writes and deletes, sweeps,
    model stores). The autoincrement ``seq`` is the watch cursor and the value
    behind consistency tokens."""

    __tablename__ = "fga_change_events"

    seq = Column(Integer, primary_key=True, autoincrement=True)
    ts = Column(DateTime, default=_now, nullable=False, index=True)
    namespace = Column(String(128), nullable=False, index=True)
    entity = Column(String(32), nullable=False)  # tuple | model
    op = Column(String(32), nullable=False)      # write | delete | sweep | put | rollback
    target = Column(String(512), nullable=True)
    actor = Column(String(36), nullable=True)


class DecisionLog(Base):
    """One row per authorization decision (check, batch-check item). Holds who
    asked, what was decided and why; never the request's context or
    attributes. Pruned after the retention window."""

    __tablename__ = "fga_decision_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts = Column(DateTime, default=_now, nullable=False, index=True)
    namespace = Column(String(128), nullable=False, index=True)
    subject = Column(String(512), nullable=False)
    action = Column(String(128), nullable=False)
    resource = Column(String(512), nullable=False)
    allowed = Column(Boolean, nullable=False)
    matched_by = Column(String(256), nullable=True)
    reason = Column(String(512), nullable=True)
    actor = Column(String(36), nullable=True)
    api_key_id = Column(String(36), nullable=True)
    latency_ms = Column(Float, nullable=True)


def _active_clause(now: datetime):
    """The read-time time-bounding predicate as a SQL clause (matches the in-memory
    store's :func:`store._is_active`):

        (starts_at IS NULL OR starts_at <= now) AND (expires_at IS NULL OR expires_at > now)

    A tuple with NULL on both bounds is always visible — exactly today's behavior."""
    return and_(
        or_(RelationTuple.starts_at.is_(None), RelationTuple.starts_at <= now),
        or_(RelationTuple.expires_at.is_(None), RelationTuple.expires_at > now),
    )


def _to_tuple(row: RelationTuple) -> Tuple:
    return Tuple(
        object_type=row.object_type,
        object_id=row.object_id,
        relation=row.relation,
        subject_type=row.subject_type,
        subject_id=row.subject_id,
        subject_relation=row.subject_relation,
        namespace=row.namespace,
    )


def _encode_cursor(created_at: datetime, row_id: str) -> str:
    """Opaque keyset cursor over (created_at, id). The token is store-internal; callers
    treat it as opaque and pass it back verbatim to fetch the next page."""
    raw = f"{(created_at.isoformat() if created_at else '')}|{row_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(cursor: str | None) -> tuple[datetime, str] | None:
    if not cursor:
        return None
    try:
        raw = base64.urlsafe_b64decode(cursor.encode()).decode()
        ts_str, row_id = raw.rsplit("|", 1)
        return datetime.fromisoformat(ts_str), row_id
    except (ValueError, TypeError):
        return None  # malformed cursor -> start from the beginning (fail-safe)


class SqlAlchemyStore:
    """A :class:`Store` backed by an AsyncSession factory.

    ``session_factory`` is a callable returning an ``AsyncSession`` context
    manager (e.g. ``async_sessionmaker(engine)``). Each call opens, uses, and
    commits its own session, so the store is safe to share across requests.
    """

    def __init__(self, session_factory, *, clock: Callable[[], datetime] | None = None) -> None:
        self._session_factory = session_factory
        # Injectable "now" for the read-time expiry filter; defaults to real (naive)
        # UTC now, matching the naive DateTime columns. Tests pass a fake clock.
        self._clock = clock or _now

    # --- TupleStore ----------------------------------------------------------

    async def write(
        self,
        t: Tuple,
        session: AsyncSession | None = None,
        *,
        expires_at: datetime | None = None,
        starts_at: datetime | None = None,
    ) -> bool:
        # Caller-supplied session: do the work, let the caller commit (atomic with
        # whatever else is in that transaction, e.g. an audit row — BE-W3). A
        # concurrent-duplicate IntegrityError then surfaces at the caller's commit.
        if session is not None:
            return await self._write_into(session, t, expires_at=expires_at, starts_at=starts_at)
        async with self._session_factory() as s:  # type: AsyncSession
            added = await self._write_into(s, t, expires_at=expires_at, starts_at=starts_at)
            try:
                await s.commit()
            except IntegrityError:
                # A concurrent writer inserted the same tuple between our _find and
                # commit (the uq_fga_tuple constraint caught it). Writing a tuple
                # is idempotent, so treat this as "already present", not an error.
                await s.rollback()
                return False
            return added

    async def _write_into(
        self,
        session: AsyncSession,
        t: Tuple,
        *,
        expires_at: datetime | None = None,
        starts_at: datetime | None = None,
    ) -> bool:
        exists = await self._find(session, t)
        if exists is not None:
            # Same identity already present: the time bound is NOT part of identity, so a
            # re-write with a new expiry/start updates the existing row in place rather
            # than duplicating it (returns False — idempotent on identity).
            exists.expires_at = expires_at
            exists.starts_at = starts_at
            return False
        session.add(
            RelationTuple(
                namespace=t.namespace,
                object_type=t.object_type,
                object_id=t.object_id,
                relation=t.relation,
                subject_type=t.subject_type,
                subject_id=t.subject_id,
                subject_relation=t.subject_relation,
                starts_at=starts_at,
                expires_at=expires_at,
            )
        )
        return True

    async def delete(self, t: Tuple, session: AsyncSession | None = None) -> bool:
        if session is not None:
            return await self._delete_into(session, t)
        async with self._session_factory() as s:
            ok = await self._delete_into(s, t)
            await s.commit()
            return ok

    async def _delete_into(self, session: AsyncSession, t: Tuple) -> bool:
        result = await session.execute(
            sa_delete(RelationTuple).where(
                and_(
                    RelationTuple.namespace == t.namespace,
                    RelationTuple.object_type == t.object_type,
                    RelationTuple.object_id == t.object_id,
                    RelationTuple.relation == t.relation,
                    RelationTuple.subject_type == t.subject_type,
                    RelationTuple.subject_id == t.subject_id,
                    RelationTuple.subject_relation.is_(t.subject_relation)
                    if t.subject_relation is None
                    else RelationTuple.subject_relation == t.subject_relation,
                )
            )
        )
        return result.rowcount > 0

    async def delete_expired(self, now: datetime | None = None) -> int:
        """Hard-delete every tuple whose ``expires_at`` is at/before ``now`` (default:
        the store clock). The read-time filter already HIDES these; this reclaims
        storage. Returns the number of rows removed. Used by the optional sweep."""
        cutoff = now if now is not None else self._clock()
        async with self._session_factory() as session:
            result = await session.execute(
                sa_delete(RelationTuple).where(
                    and_(
                        RelationTuple.expires_at.is_not(None),
                        RelationTuple.expires_at <= cutoff,
                    )
                )
            )
            await session.commit()
            return result.rowcount or 0

    async def list_for_object(
        self, *, object_type: str, object_id: str, relation: str, namespace: str
    ) -> list[Tuple]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(RelationTuple).where(
                    and_(
                        RelationTuple.namespace == namespace,
                        RelationTuple.object_type == object_type,
                        RelationTuple.object_id == object_id,
                        RelationTuple.relation == relation,
                        _active_clause(self._clock()),
                    )
                )
            )
            return [_to_tuple(r) for r in result.scalars().all()]

    async def query(
        self,
        *,
        namespace: str,
        object_type: str | None = None,
        object_id: str | None = None,
        relation: str | None = None,
        subject_type: str | None = None,
        subject_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Tuple]:
        conditions = [RelationTuple.namespace == namespace, _active_clause(self._clock())]
        if object_type is not None:
            conditions.append(RelationTuple.object_type == object_type)
        if object_id is not None:
            conditions.append(RelationTuple.object_id == object_id)
        if relation is not None:
            conditions.append(RelationTuple.relation == relation)
        if subject_type is not None:
            conditions.append(RelationTuple.subject_type == subject_type)
        if subject_id is not None:
            conditions.append(RelationTuple.subject_id == subject_id)
        async with self._session_factory() as session:
            result = await session.execute(
                # Stable, deterministic order (created_at, then id as tiebreaker) so
                # limit/offset paging is lossless — without an ORDER BY the same
                # offset can re-return or skip rows across pages. (Rows sharing a
                # coarse-resolution timestamp order by their id, not insertion.)
                select(RelationTuple)
                .where(and_(*conditions))
                .order_by(RelationTuple.created_at, RelationTuple.id)
                .limit(limit)
                .offset(offset)
            )
            return [_to_tuple(r) for r in result.scalars().all()]

    async def query_page(
        self,
        *,
        namespace: str,
        object_type: str | None = None,
        object_id: str | None = None,
        relation: str | None = None,
        subject_type: str | None = None,
        subject_id: str | None = None,
        limit: int = 100,
        cursor: str | None = None,
    ) -> tuple[list[Tuple], str | None]:
        """Keyset (cursor) pagination over the stable (created_at, id) order. Returns
        (rows, next_cursor) where next_cursor is an opaque token for the next page, or
        None when the last page is reached. Constant-cost per page regardless of depth
        into the result set (unlike offset). A malformed cursor is treated as the start."""
        conditions = [RelationTuple.namespace == namespace, _active_clause(self._clock())]
        if object_type is not None:
            conditions.append(RelationTuple.object_type == object_type)
        if object_id is not None:
            conditions.append(RelationTuple.object_id == object_id)
        if relation is not None:
            conditions.append(RelationTuple.relation == relation)
        if subject_type is not None:
            conditions.append(RelationTuple.subject_type == subject_type)
        if subject_id is not None:
            conditions.append(RelationTuple.subject_id == subject_id)
        after = _decode_cursor(cursor)
        if after is not None:
            c_ts, c_id = after
            conditions.append(or_(
                RelationTuple.created_at > c_ts,
                and_(RelationTuple.created_at == c_ts, RelationTuple.id > c_id),
            ))
        async with self._session_factory() as session:
            result = await session.execute(
                select(RelationTuple).where(and_(*conditions))
                .order_by(RelationTuple.created_at, RelationTuple.id)
                .limit(limit + 1)  # one extra row to detect a next page
            )
            rows = list(result.scalars().all())
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = _encode_cursor(rows[-1].created_at, rows[-1].id) if (has_more and rows) else None
        return [_to_tuple(r) for r in rows], next_cursor

    async def _find(self, session: AsyncSession, t: Tuple) -> RelationTuple | None:
        result = await session.execute(
            select(RelationTuple).where(
                and_(
                    RelationTuple.namespace == t.namespace,
                    RelationTuple.object_type == t.object_type,
                    RelationTuple.object_id == t.object_id,
                    RelationTuple.relation == t.relation,
                    RelationTuple.subject_type == t.subject_type,
                    RelationTuple.subject_id == t.subject_id,
                    RelationTuple.subject_relation.is_(t.subject_relation)
                    if t.subject_relation is None
                    else RelationTuple.subject_relation == t.subject_relation,
                )
            )
        )
        return result.scalar_one_or_none()

    # --- ModelStore ----------------------------------------------------------

    async def get_model(self, namespace: str) -> AuthorizationModel | None:
        async with self._session_factory() as session:
            row = await session.get(StoredModel, namespace)
            if row is None:
                return None
            return AuthorizationModel.from_dict(json.loads(row.model_json))

    async def put_model(self, namespace: str, model: AuthorizationModel, session: AsyncSession | None = None) -> None:
        if session is not None:
            await self._put_model_into(session, namespace, model)
            return
        async with self._session_factory() as s:
            await self._put_model_into(s, namespace, model)
            await s.commit()

    async def _put_model_into(self, session: AsyncSession, namespace: str, model: AuthorizationModel) -> None:
        row = await session.get(StoredModel, namespace)
        payload = json.dumps(model.to_dict())
        if row is None:
            session.add(StoredModel(namespace=namespace, model_json=payload))
        else:
            row.model_json = payload

    # --- PolicyStore ---------------------------------------------------------

    async def list_policies(self, namespace: str) -> list[dict]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(StoredPolicy).where(StoredPolicy.namespace == namespace)
            )
            return [json.loads(r.policy_json) for r in result.scalars().all()]

    async def put_policy(self, namespace: str, policy: dict, session: AsyncSession | None = None) -> None:
        pid = policy.get("id")
        if not pid:
            raise ValueError("policy must have an 'id'")
        if session is not None:
            await self._put_policy_into(session, namespace, pid, policy)
            return
        async with self._session_factory() as s:
            await self._put_policy_into(s, namespace, pid, policy)
            await s.commit()

    async def _put_policy_into(self, session: AsyncSession, namespace: str, pid: str, policy: dict) -> None:
        row = await session.get(StoredPolicy, {"id": pid, "namespace": namespace})
        payload = json.dumps(policy)
        if row is None:
            session.add(StoredPolicy(id=pid, namespace=namespace, policy_json=payload))
        else:
            row.policy_json = payload

    async def delete_policy(self, namespace: str, policy_id: str, session: AsyncSession | None = None) -> bool:
        if session is not None:
            return await self._delete_policy_into(session, namespace, policy_id)
        async with self._session_factory() as s:
            ok = await self._delete_policy_into(s, namespace, policy_id)
            await s.commit()
            return ok

    async def _delete_policy_into(self, session: AsyncSession, namespace: str, policy_id: str) -> bool:
        result = await session.execute(
            sa_delete(StoredPolicy).where(
                and_(
                    StoredPolicy.namespace == namespace,
                    StoredPolicy.id == policy_id,
                )
            )
        )
        return result.rowcount > 0

    async def sweep_expired(self, now: datetime | None = None) -> int:
        """Hard-delete rows whose ``expires_at`` is at/in the past (storage reclamation).

        The read-time filter already HIDES these rows from every evaluation, so this is
        purely a maintenance pass — it never changes any decision. Returns the count of
        rows removed. ``now`` defaults to the store's clock."""
        cutoff = now if now is not None else self._clock()
        async with self._session_factory() as session:
            result = await session.execute(
                sa_delete(RelationTuple).where(
                    and_(
                        RelationTuple.expires_at.is_not(None),
                        RelationTuple.expires_at <= cutoff,
                    )
                )
            )
            await session.commit()
            return result.rowcount or 0

    async def create_all(self, engine) -> None:
        """Create the engine's tables on the given AsyncEngine (dev convenience)."""
        async with engine.begin() as conn:
            await conn.run_sync(
                Base.metadata.create_all,
                tables=[RelationTuple.__table__, StoredModel.__table__, StoredPolicy.__table__,
                        ModelVersion.__table__],
            )
