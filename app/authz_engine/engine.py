"""The combined authorization engine — one `check`, three models.

A check is answered by consulting, in order:

  1. ABAC  — attribute policies. A matching **deny** short-circuits to DENY
             (deny overrides everything). A matching allow is remembered.
  2. ReBAC — the relationship graph. The ``action`` is evaluated as a relation
             on the resource (``check_relation``). A grant here => ALLOW.
             RBAC (roles / hierarchy / permissions) is modeled as relationship
             tuples (see ``rbac.py``), so it is resolved on this same path.
  3. If ABAC produced an allow and nothing denied => ALLOW.
  4. Otherwise => DENY (default-deny).

Subjects and resources are ``"type:id"`` strings. ``action`` is a relation
name. The engine is identity-agnostic: the subject id is any opaque string.
"""

from __future__ import annotations

from typing import Any

from . import abac
from .expand import list_subjects as _list_subjects
from .model import AuthorizationModel
from .rebac import DEFAULT_MAX_DEPTH, DEFAULT_MAX_RESOLUTIONS, check_relation, explain_relation
from .store import OverlayStore, Store
from .types import Decision, TraceStep, Tuple


def _parse_tuple(object: str, relation: str, subject: str, namespace: str) -> Tuple:
    o_type, o_id = _split(object, "object")
    s_type, s_rest = _split(subject, "subject")
    sub_relation = None
    s_id = s_rest
    if "#" in s_rest:
        s_id, sub_relation = s_rest.split("#", 1)
    return Tuple(o_type, o_id, relation, s_type, s_id, sub_relation, namespace)


# Upper bound on candidate objects evaluated by list_objects — caps worst-case
# cost so a tenant can't trigger an unbounded scan (DoS guard).
DEFAULT_LIST_SCAN = 1000


def _split(ref: str, what: str) -> tuple[str, str]:
    if ":" not in ref:
        raise ValueError(f"{what} must be 'type:id', got {ref!r}")
    t, i = ref.split(":", 1)
    if not t or not i:
        raise ValueError(f"{what} must be 'type:id', got {ref!r}")
    return t, i


class AuthorizationEngine:
    # The engine stays env-agnostic: it never imports the service config. These
    # bounds default to the module constants and are *injected at construction* by
    # the service wiring (db.py) from BASTION_* settings — so an operator can tune
    # them without the engine depending on any configuration source.
    def __init__(
        self,
        store: Store,
        *,
        max_depth: int = DEFAULT_MAX_DEPTH,
        max_resolutions: int = DEFAULT_MAX_RESOLUTIONS,
        default_list_scan: int = DEFAULT_LIST_SCAN,
    ) -> None:
        self.store = store
        self.max_depth = max_depth
        self.max_resolutions = max_resolutions
        self.default_list_scan = default_list_scan

    # --- core decisions ------------------------------------------------------

    async def _decide(
        self,
        *,
        subject: str,
        action: str,
        resource: str,
        context: dict[str, Any] | None,
        subject_attributes: dict[str, Any] | None,
        resource_attributes: dict[str, Any] | None,
        namespace: str,
        with_trace: bool,
        context_tuples: list[Tuple] | None = None,
    ) -> Decision:
        s_type, s_id = _split(subject, "subject")
        r_type, r_id = _split(resource, "resource")
        trace: list[TraceStep] = []
        # Contextual tuples are ephemeral, per-request relationships (never stored)
        # layered over the persistent store for THIS evaluation only.
        store = OverlayStore(self.store, context_tuples) if context_tuples else self.store

        # 1) ABAC
        policies = await store.list_policies(namespace)
        abac_result = {"decision": abac.NEUTRAL, "matched_policy": None, "reason": ""}
        if policies:
            # Trusted identity (type/id) is set LAST so caller-supplied attribute
            # bags can never overwrite it. Everything else in these bags is
            # caller-asserted and must not be trusted for identity decisions.
            attrs = {
                "subject": {**(subject_attributes or {}), "type": s_type, "id": s_id},
                "resource": {**(resource_attributes or {}), "type": r_type, "id": r_id},
                "action": action,
                "context": context or {},
            }
            abac_result = abac.evaluate(
                policies, resource_type=r_type, action=action, attributes=attrs
            )
            if with_trace:
                trace.append(
                    TraceStep(0, f"ABAC: {abac_result['reason']}", "abac",
                              abac_result["decision"] != abac.NEUTRAL)
                )
            if abac_result["decision"] == "deny":
                return Decision(
                    allowed=False, subject=subject, action=action, resource=resource,
                    reason=abac_result["reason"], matched_by="abac",
                    namespace=namespace, trace=trace,
                )

        # 2) ReBAC (also resolves RBAC-as-tuples)
        model = await store.get_model(namespace)
        if with_trace:
            rebac_allowed, rebac_trace = await explain_relation(
                store, model, object_type=r_type, object_id=r_id, relation=action,
                subject_type=s_type, subject_id=s_id, namespace=namespace,
                max_depth=self.max_depth, max_resolutions=self.max_resolutions,
            )
            trace.extend(rebac_trace)
        else:
            rebac_allowed = await check_relation(
                store, model, object_type=r_type, object_id=r_id, relation=action,
                subject_type=s_type, subject_id=s_id, namespace=namespace,
                max_depth=self.max_depth, max_resolutions=self.max_resolutions,
            )
        if rebac_allowed:
            return Decision(
                allowed=True, subject=subject, action=action, resource=resource,
                reason="relationship grants access", matched_by="rebac",
                namespace=namespace, trace=trace,
            )

        # 3) ABAC allow
        if abac_result["decision"] == "allow":
            return Decision(
                allowed=True, subject=subject, action=action, resource=resource,
                reason=abac_result["reason"], matched_by="abac",
                namespace=namespace, trace=trace,
            )

        # 4) default deny
        return Decision(
            allowed=False, subject=subject, action=action, resource=resource,
            reason="no relationship or policy grants access (default deny)",
            matched_by=None, namespace=namespace, trace=trace,
        )

    async def check(
        self,
        *,
        subject: str,
        action: str,
        resource: str,
        context: dict[str, Any] | None = None,
        subject_attributes: dict[str, Any] | None = None,
        resource_attributes: dict[str, Any] | None = None,
        namespace: str = "default",
        context_tuples: list[Tuple] | None = None,
    ) -> Decision:
        return await self._decide(
            subject=subject, action=action, resource=resource, context=context,
            subject_attributes=subject_attributes, resource_attributes=resource_attributes,
            namespace=namespace, with_trace=False, context_tuples=context_tuples,
        )

    async def explain(
        self,
        *,
        subject: str,
        action: str,
        resource: str,
        context: dict[str, Any] | None = None,
        subject_attributes: dict[str, Any] | None = None,
        resource_attributes: dict[str, Any] | None = None,
        namespace: str = "default",
        context_tuples: list[Tuple] | None = None,
    ) -> Decision:
        return await self._decide(
            subject=subject, action=action, resource=resource, context=context,
            subject_attributes=subject_attributes, resource_attributes=resource_attributes,
            namespace=namespace, with_trace=True, context_tuples=context_tuples,
        )

    # --- expansion: list-objects / list-subjects ----------------------------

    async def list_objects(
        self, *, subject: str, relation: str, object_type: str,
        namespace: str = "default", limit: int = 1000,
        max_scan: int | None = None,
        context_tuples: list[Tuple] | None = None,
    ) -> list[str]:
        """Which ``object_type:id`` refs can ``subject`` reach via ``relation``.

        Each candidate is evaluated with the FULL ``check`` (ABAC + ReBAC), so the
        result is exactly consistent with ``check`` — it never lists an object a
        ``check`` would deny (e.g. via an ABAC deny policy), nor omits one a check
        would allow.

        **Candidate generation.** Two strategies produce the candidate set; both feed
        the SAME full ``check``, so they only change *which* objects are checked, never
        the answer for a given object:

          * **Reverse-index walk (fast path).** A bounded backward walk from ``subject``
            over tuple edges (``query(subject_type=, subject_id=)``) gathers every
            object of ``object_type`` that has *any* tuple path from the subject —
            directly, via group/userset membership, via a computed-userset rewrite, or
            via a tuple-to-userset (parent) hop. This is a provable SUPERSET of the true
            answer (every grant ``check`` can prove originates at some tuple whose
            subject side is reachable from the subject within ``max_depth``), so running
            ``check`` on it yields EXACTLY the same set as scanning the whole namespace,
            at cost proportional to the subject's reachable neighbourhood instead of the
            tenant's object count.

          * **Bounded full-namespace scan (fallback).** Used when a grant could exist
            with NO tuple path the reverse walk can enumerate — i.e. an ABAC *allow*
            policy that could apply here, a wildcard/``*`` subject sentinel in the
            namespace, or when the reverse walk itself overflows the scan bound. When in
            doubt the engine falls back: correctness beats speed.

        **Bounded scan (DoS guard):** the fallback evaluates at most ``max_scan``
        distinct candidates; the reverse walk is likewise capped at ``max_scan``
        candidate objects (overflow => fallback). Worst-case cost stays
        O(max_scan · check) regardless of how many objects the tenant has.
        """
        _split(subject, "subject")  # validate shape
        # None => use the engine-configured default scan bound (injected from
        # BASTION_AUTHZ_DEFAULT_LIST_SCAN at construction); an explicit caller value wins.
        scan = max_scan if max_scan is not None else self.default_list_scan
        store = OverlayStore(self.store, context_tuples) if context_tuples else self.store

        # Decide candidate-generation strategy. The reverse walk is only sound when no
        # grant can reach an object the subject has NO tuple path to. Detect those
        # constructs conservatively; on ANY doubt, fall back to the bounded scan.
        candidates = await self._reverse_candidates(
            store, subject=subject, relation=relation, object_type=object_type,
            namespace=namespace, scan=scan,
        )
        if candidates is None:
            candidates = await self._scan_candidates(
                store, object_type=object_type, namespace=namespace, scan=scan,
            )

        allowed: list[str] = []
        for oid in candidates:
            decision = await self.check(
                subject=subject, action=relation, resource=f"{object_type}:{oid}",
                namespace=namespace, context_tuples=context_tuples,
            )
            if decision.allowed:
                allowed.append(f"{object_type}:{oid}")
                if len(allowed) >= limit:
                    break
        return allowed

    async def _scan_candidates(
        self, store: Store, *, object_type: str, namespace: str, scan: int,
    ) -> list[str]:
        """The original bounded full-namespace candidate set: up to ``scan`` distinct
        object ids of ``object_type`` appearing in any tuple, sorted. This is the
        always-correct fallback (a superset of every reachable object)."""
        rows = await store.query(
            namespace=namespace, object_type=object_type, limit=max(scan * 5, 1000)
        )
        seen: set[str] = set()
        candidates: list[str] = []
        for t in rows:
            if t.object_id not in seen:
                seen.add(t.object_id)
                candidates.append(t.object_id)
                if len(candidates) >= scan:
                    break
        candidates.sort()
        return candidates

    async def _reverse_candidates(
        self, store: Store, *, subject: str, relation: str, object_type: str,
        namespace: str, scan: int,
    ) -> list[str] | None:
        """Reverse-index candidate superset, or ``None`` to signal "fall back to scan".

        Walks BACKWARD from ``subject`` over tuple edges using the by-subject reverse
        index (``query(subject_type=, subject_id=)``). Returns a sorted list of object
        ids of ``object_type`` that have at least one tuple path from the subject — a
        provable superset of what ``check`` can grant via relationships.

        Returns ``None`` (=> caller uses the full scan) when a grant could exist with no
        enumerable tuple path: an applicable ABAC allow policy, a ``*`` wildcard subject
        sentinel in the namespace, or a reverse walk that overflows ``scan``.
        """
        # --- Fallback condition 1: ABAC allow policies that could apply here. ---
        # An allow policy can grant check-true for an object the subject has no tuple
        # path to; the reverse walk would miss it. Deny-only policies are safe (they
        # can only REMOVE objects the relationship already granted), so they don't force
        # a fallback. We are conservative on applicability: any allow whose resource is
        # this object_type (or "*") and whose actions include this relation (or "*").
        for policy in await store.list_policies(namespace):
            if policy.get("effect", "allow") != "allow":
                continue
            res = policy.get("resource", "*")
            if res not in ("*", object_type):
                continue
            actions = policy.get("actions", ["*"])
            if "*" in actions or relation in actions:
                return None  # an allow could grant outside the relationship graph

        s_type, s_id = _split(subject, "subject")

        # The frontier holds userset nodes the subject is known to (transitively) be a
        # member of: (type, id, subject_relation). The subject itself is the seed
        # concrete node (subject_relation=None). Walking BACKWARD from a node means:
        # find every tuple whose SUBJECT side equals this node; each such tuple's OBJECT
        # side (o_type:o_id) is reachable, and (o_type, o_id, o_relation) becomes a new
        # userset node (so e.g. group:eng#member's holders inherit document tuples that
        # name group:eng#member as subject). Depth bounds the transitive walk exactly as
        # the forward evaluator's max_depth bounds the recursion.
        seed = (s_type, s_id, None)
        frontier: list[tuple[str, str, str | None]] = [seed]
        visited: set[tuple[str, str, str | None]] = {seed}
        candidates: set[str] = set()

        depth = 0
        while frontier and depth <= self.max_depth:
            next_frontier: list[tuple[str, str, str | None]] = []
            for node_type, node_id, node_rel in frontier:
                # Reverse lookup: every tuple whose subject side is this node. The
                # by-subject index makes this a first-class indexed read (SqlAlchemy
                # ix_fga_tuple_subject). subject_relation can't be passed to
                # query() (it filters only on subject_type/subject_id), so we filter it
                # client-side after the indexed read.
                rows = await store.query(
                    namespace=namespace, subject_type=node_type, subject_id=node_id,
                    limit=max(scan * 5, 1000),
                )
                for t in rows:
                    if t.subject_relation != node_rel:
                        continue  # this row's subject is a different userset node
                    # --- Fallback condition 2: a '*' wildcard subject sentinel. ---
                    # If an operator uses subject_id == "*" as a public marker, an
                    # object can grant to subjects that have no real tuple edge to it.
                    # The reverse walk from a concrete subject can't enumerate that, so
                    # bail to the full scan. (Detected lazily as we read tuples.)
                    if t.subject_id == "*":
                        return None
                    if t.object_type == object_type:
                        candidates.add(t.object_id)
                        # --- Fallback condition 3: reverse walk overflow. ---
                        # Preserve the DoS bound: if the reachable candidate set itself
                        # exceeds the scan budget, defer to the bounded scan rather than
                        # silently truncating to an arbitrary subset.
                        if len(candidates) > scan:
                            return None
                    # Enqueue this object as TWO reachable nodes so every backward edge
                    # is followed transitively:
                    #   * userset node (o_type, o_id, o_relation) — catches tuples whose
                    #     subject is the userset o_type:o_id#o_relation (group members,
                    #     computed-userset rewrites where another relation routes in).
                    #   * concrete node (o_type, o_id, None) — catches tuples that name
                    #     o_type:o_id as a PLAIN subject (subject_relation=None). This is
                    #     the tuple-to-userset / parent edge: a `parent` tuple stores the
                    #     parent object as a plain subject, so reaching the parent must
                    #     enqueue its concrete node to discover children that point at it.
                    for nxt in (
                        (t.object_type, t.object_id, t.relation),
                        (t.object_type, t.object_id, None),
                    ):
                        if nxt not in visited:
                            visited.add(nxt)
                            next_frontier.append(nxt)
                            if len(visited) > max(scan * 5, 5000):
                                # Graph fan-out guard: a pathological membership graph
                                # could blow up the frontier; fall back rather than walk
                                # unbounded.
                                return None
            frontier = next_frontier
            depth += 1

        return sorted(candidates)

    async def list_subjects(
        self, *, object: str, relation: str, namespace: str = "default",
        subject_type: str | None = None, context_tuples: list[Tuple] | None = None,
    ) -> list[str]:
        """All concrete subjects holding ``relation`` on ``object``."""
        o_type, o_id = _split(object, "object")
        store = OverlayStore(self.store, context_tuples) if context_tuples else self.store
        model = await store.get_model(namespace)
        return await _list_subjects(
            store, model, object_type=o_type, object_id=o_id, relation=relation,
            namespace=namespace, subject_type=subject_type, max_depth=self.max_depth,
        )

    @staticmethod
    def parse_context_tuples(items: list[dict], namespace: str = "default") -> list[Tuple]:
        """Parse ``[{object, relation, subject}, ...]`` into contextual Tuples."""
        return [
            _parse_tuple(it["object"], it["relation"], it["subject"], namespace)
            for it in items
        ]

    # --- tuple management (pass-through) ------------------------------------

    async def write_tuple(
        self, *, object: str, relation: str, subject: str, namespace: str = "default",
        session: Any = None, expires_at: Any = None, starts_at: Any = None,
    ) -> bool:
        # ``expires_at``/``starts_at`` are an optional storage-level time bound (NULL on
        # both = always active = legacy). They are NEVER part of the Tuple identity —
        # re-writing the same triple with a new bound updates the row, not a duplicate.
        o_type, o_id = _split(object, "object")
        s_type, s_rest = _split(subject, "subject")
        sub_relation: str | None = None
        s_id = s_rest
        if "#" in s_rest:
            s_id, sub_relation = s_rest.split("#", 1)
        return await self.store.write(
            Tuple(o_type, o_id, relation, s_type, s_id, sub_relation, namespace),
            session=session, expires_at=expires_at, starts_at=starts_at,
        )

    async def delete_tuple(
        self, *, object: str, relation: str, subject: str, namespace: str = "default",
        session: Any = None,
    ) -> bool:
        o_type, o_id = _split(object, "object")
        s_type, s_rest = _split(subject, "subject")
        sub_relation: str | None = None
        s_id = s_rest
        if "#" in s_rest:
            s_id, sub_relation = s_rest.split("#", 1)
        return await self.store.delete(
            Tuple(o_type, o_id, relation, s_type, s_id, sub_relation, namespace), session=session
        )

    async def read_tuples(self, *, namespace: str = "default", **filters: Any) -> list[Tuple]:
        return await self.store.query(namespace=namespace, **filters)

    async def read_tuples_page(
        self, *, namespace: str = "default", limit: int = 100, cursor: str | None = None, **filters: Any
    ) -> tuple[list[Tuple], str | None]:
        """Cursor (keyset) page of tuples. Returns (rows, next_cursor) — next_cursor is an
        opaque token to fetch the next page, or None on the last page."""
        return await self.store.query_page(namespace=namespace, limit=limit, cursor=cursor, **filters)

    # --- model management ----------------------------------------------------

    async def put_model(self, model: AuthorizationModel, *, namespace: str = "default", session: Any = None) -> None:
        await self.store.put_model(namespace, model, session=session)

    async def get_model(self, *, namespace: str = "default") -> AuthorizationModel | None:
        return await self.store.get_model(namespace)

    # --- policy management ---------------------------------------------------

    async def put_policy(self, policy: dict, *, namespace: str = "default", session: Any = None) -> None:
        await self.store.put_policy(namespace, policy, session=session)

    async def list_policies(self, *, namespace: str = "default") -> list[dict]:
        return await self.store.list_policies(namespace)

    async def delete_policy(self, policy_id: str, *, namespace: str = "default", session: Any = None) -> bool:
        return await self.store.delete_policy(namespace, policy_id, session=session)
