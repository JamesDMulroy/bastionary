"""Storage-agnostic persistence interfaces for the engine.

The engine never talks to a database directly. It talks to these Protocols, so
the same evaluation logic runs against an in-memory store (tests, embedding,
edge caches) or a SQLAlchemy-backed store (the Bastionary service) with no change.

A backing store must provide three things: relationship tuples (ReBAC), the
authorization model (the DSL/JSON schema), and attribute policies (ABAC).
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Protocol, runtime_checkable

from .model import AuthorizationModel
from .types import Tuple


def _utcnow() -> datetime:
    """Default clock: naive UTC now (matches the SQL store's naive DateTime columns)."""
    return datetime.now(UTC).replace(tzinfo=None)


def _is_active(starts_at: datetime | None, expires_at: datetime | None, now: datetime) -> bool:
    """The read-time time-bounding predicate, identical across every store.

    A tuple is VISIBLE only when it has started and has not yet expired:
        (starts_at IS NULL OR starts_at <= now) AND (expires_at IS NULL OR expires_at > now)
    NULL on both bounds = always active = exactly today's (legacy) behavior. Filtering
    happens on the stored row BEFORE a ``Tuple`` value is constructed, so expiry never
    enters the engine's identity/dedupe/visited set.
    """
    if starts_at is not None and not (starts_at <= now):
        return False
    if expires_at is not None and not (expires_at > now):
        return False
    return True

# Mutating store methods accept an optional opaque ``session`` transaction handle.
# When None (the default), the store manages and commits its own transaction.
# When a caller passes one (e.g. the service's request transaction), the store
# does its work on that transaction and does NOT commit — the caller owns the
# commit, so the mutation and any sibling rows (e.g. an audit row) are atomic.
# Typed ``Any`` so the engine stays storage-agnostic (no SQLAlchemy import here);
# stores that have no transaction concept (InMemoryStore) simply ignore it.


@runtime_checkable
class TupleStore(Protocol):
    async def write(
        self,
        t: Tuple,
        session: Any = None,
        *,
        expires_at: datetime | None = None,
        starts_at: datetime | None = None,
    ) -> bool:
        """Persist a tuple. Idempotent — returns False if it already existed.

        ``expires_at``/``starts_at`` are an optional STORAGE-level time bound (NULL on
        both = always active). They are NEVER part of the ``Tuple`` identity; re-writing
        the same identity with a new bound updates the stored bound in place rather than
        creating a duplicate.
        """
        ...

    async def delete(self, t: Tuple, session: Any = None) -> bool:
        """Remove a tuple. Returns True if a tuple was removed."""
        ...

    async def list_for_object(
        self, *, object_type: str, object_id: str, relation: str, namespace: str
    ) -> list[Tuple]:
        """All tuples on (object_type:object_id, relation), regardless of subject."""
        ...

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
        """Filtered read for the management API."""
        ...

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
        """Keyset (cursor) pagination. Returns (rows, next_cursor); next_cursor is an
        opaque store-internal token, or None on the last page. A malformed cursor starts
        from the beginning."""
        ...


@runtime_checkable
class ModelStore(Protocol):
    async def get_model(self, namespace: str) -> AuthorizationModel | None: ...
    async def put_model(self, namespace: str, model: AuthorizationModel, session: Any = None) -> None: ...


@runtime_checkable
class PolicyStore(Protocol):
    async def list_policies(self, namespace: str) -> list[dict]:
        """ABAC policies as plain dicts (see abac.py for the expected shape)."""
        ...

    async def put_policy(self, namespace: str, policy: dict, session: Any = None) -> None: ...
    async def delete_policy(self, namespace: str, policy_id: str, session: Any = None) -> bool: ...


@runtime_checkable
class Store(TupleStore, ModelStore, PolicyStore, Protocol):
    """A backing store that satisfies all three surfaces."""


# --- Reference in-memory implementation -------------------------------------


class InMemoryStore:
    """Thread-unsafe, process-local store. For tests, embedding, and demos.

    Implements the full :class:`Store` surface. Production deployments use the
    SQLAlchemy store in the Bastionary service instead.
    """

    def __init__(self, *, clock: Callable[[], datetime] | None = None) -> None:
        self._tuples: set[Tuple] = set()
        self._models: dict[str, AuthorizationModel] = {}
        self._policies: dict[str, list[dict]] = {}
        # Time bounds live in a SIDE table keyed by the tuple identity, so the stored
        # ``Tuple`` value object stays unchanged (no expiry in its hash/eq/dedupe).
        self._bounds: dict[Tuple, tuple[datetime | None, datetime | None]] = {}
        # Injectable "now" so tests can control time; defaults to real UTC now.
        self._clock = clock or _utcnow

    def _active(self, t: Tuple, now: datetime) -> bool:
        starts_at, expires_at = self._bounds.get(t, (None, None))
        return _is_active(starts_at, expires_at, now)

    # TupleStore — ``session`` is ignored (an in-memory store has no transaction).
    async def write(
        self,
        t: Tuple,
        session: Any = None,
        *,
        expires_at: datetime | None = None,
        starts_at: datetime | None = None,
    ) -> bool:
        # Re-writing the same identity updates its time bound in place (expiry is not
        # part of identity), so this never duplicates the tuple.
        existed = t in self._tuples
        self._tuples.add(t)
        self._bounds[t] = (starts_at, expires_at)
        return not existed

    async def delete(self, t: Tuple, session: Any = None) -> bool:
        if t in self._tuples:
            self._tuples.discard(t)
            self._bounds.pop(t, None)
            return True
        return False

    async def list_for_object(
        self, *, object_type: str, object_id: str, relation: str, namespace: str
    ) -> list[Tuple]:
        now = self._clock()
        return [
            t
            for t in self._tuples
            if t.namespace == namespace
            and t.object_type == object_type
            and t.object_id == object_id
            and t.relation == relation
            and self._active(t, now)
        ]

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
        now = self._clock()
        out = []
        for t in self._tuples:
            if t.namespace != namespace:
                continue
            if not self._active(t, now):
                continue
            if object_type is not None and t.object_type != object_type:
                continue
            if object_id is not None and t.object_id != object_id:
                continue
            if relation is not None and t.relation != relation:
                continue
            if subject_type is not None and t.subject_type != subject_type:
                continue
            if subject_id is not None and t.subject_id != subject_id:
                continue
            out.append(t)
        out.sort(key=lambda t: t.key())
        return out[offset : offset + limit]

    async def query_page(self, *, namespace, object_type=None, object_id=None, relation=None,
                         subject_type=None, subject_id=None, limit=100, cursor=None):
        # In-memory has no row timestamps, so the cursor is an opaque offset token over
        # the same stable key() order (consistent paging; the token stays store-internal).
        offset = 0
        if cursor:
            try:
                offset = max(0, int(base64.urlsafe_b64decode(cursor.encode()).decode()))
            except (ValueError, TypeError):
                offset = 0
        rows = await self.query(namespace=namespace, object_type=object_type, object_id=object_id,
                                relation=relation, subject_type=subject_type, subject_id=subject_id,
                                limit=limit + 1, offset=offset)
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = base64.urlsafe_b64encode(str(offset + limit).encode()).decode() if has_more else None
        return rows, next_cursor

    # ModelStore
    async def get_model(self, namespace: str) -> AuthorizationModel | None:
        return self._models.get(namespace)

    async def put_model(self, namespace: str, model: AuthorizationModel, session: Any = None) -> None:
        self._models[namespace] = model

    # PolicyStore
    async def list_policies(self, namespace: str) -> list[dict]:
        return list(self._policies.get(namespace, []))

    async def put_policy(self, namespace: str, policy: dict, session: Any = None) -> None:
        bucket = self._policies.setdefault(namespace, [])
        bucket[:] = [p for p in bucket if p.get("id") != policy.get("id")]
        bucket.append(policy)

    async def delete_policy(self, namespace: str, policy_id: str, session: Any = None) -> bool:
        bucket = self._policies.get(namespace, [])
        before = len(bucket)
        bucket[:] = [p for p in bucket if p.get("id") != policy_id]
        return len(bucket) < before


class OverlayStore:
    """A read-only view of a base store plus ephemeral *contextual tuples*.

    Contextual tuples are passed per-request (e.g. "treat alice as a member of
    this group *for this check only*") and are NEVER persisted. The overlay
    merges them into the tuple reads the evaluator does; the model and policies
    pass straight through to the base. Writes are rejected — a contextual overlay
    is immutable.
    """

    def __init__(self, base: Store, extra: list[Tuple]) -> None:
        self._base = base
        self._extra = list(extra)

    async def write(self, t: Tuple, session: Any = None, *, expires_at: datetime | None = None,
                    starts_at: datetime | None = None) -> bool:  # pragma: no cover - not used in eval
        raise RuntimeError("OverlayStore is read-only (contextual tuples are not persisted)")

    async def delete(self, t: Tuple, session: Any = None) -> bool:  # pragma: no cover
        raise RuntimeError("OverlayStore is read-only")

    async def list_for_object(
        self, *, object_type: str, object_id: str, relation: str, namespace: str
    ) -> list[Tuple]:
        rows = await self._base.list_for_object(
            object_type=object_type, object_id=object_id, relation=relation, namespace=namespace
        )
        extra = [
            t for t in self._extra
            if t.namespace == namespace
            and t.object_type == object_type
            and t.object_id == object_id
            and t.relation == relation
        ]
        return rows + [t for t in extra if t not in rows]

    async def query(self, *, namespace: str, object_type=None, object_id=None,
                    relation=None, subject_type=None, subject_id=None,
                    limit: int = 100, offset: int = 0) -> list[Tuple]:
        rows = await self._base.query(
            namespace=namespace, object_type=object_type, object_id=object_id,
            relation=relation, subject_type=subject_type, subject_id=subject_id,
            limit=limit, offset=offset,
        )
        def _match(t: Tuple) -> bool:
            return (
                t.namespace == namespace
                and (object_type is None or t.object_type == object_type)
                and (object_id is None or t.object_id == object_id)
                and (relation is None or t.relation == relation)
                and (subject_type is None or t.subject_type == subject_type)
                and (subject_id is None or t.subject_id == subject_id)
            )
        extra = [t for t in self._extra if _match(t) and t not in rows]
        return rows + extra

    async def query_page(self, *, namespace, object_type=None, object_id=None, relation=None,
                         subject_type=None, subject_id=None, limit=100, cursor=None):  # pragma: no cover
        # Contextual tuples are ephemeral and never paged; the management list path uses
        # the persistent base store directly. Delegate so the protocol is satisfied.
        return await self._base.query_page(
            namespace=namespace, object_type=object_type, object_id=object_id,
            relation=relation, subject_type=subject_type, subject_id=subject_id,
            limit=limit, cursor=cursor,
        )

    async def get_model(self, namespace: str):
        return await self._base.get_model(namespace)

    async def put_model(self, namespace, model, session: Any = None):  # pragma: no cover
        raise RuntimeError("OverlayStore is read-only")

    async def list_policies(self, namespace: str) -> list[dict]:
        return await self._base.list_policies(namespace)

    async def put_policy(self, namespace, policy, session: Any = None):  # pragma: no cover
        raise RuntimeError("OverlayStore is read-only")

    async def delete_policy(self, namespace, policy_id, session: Any = None):  # pragma: no cover
        raise RuntimeError("OverlayStore is read-only")
