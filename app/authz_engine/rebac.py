"""ReBAC / Zanzibar relationship-graph evaluation.

The single recursive evaluator powers BOTH `check` and `explain`: the boolean
answer and the human-readable trace come from one code path, so an explanation
can never disagree with the decision it explains.

Rewrite rules handled (the relationship-graph 1.1 core):
  - This              direct tuples + userset (group#member) subjects
  - ComputedUserset   another relation on the same object
  - TupleToUserset    "viewer from parent" — hop a tupleset, check on the target
  - Union             a or b        (any child grants)
  - Intersection      a and b       (all children grant)
  - Exclusion         a but not b   (base grants and subtract does not)

Safety: a `visited` set breaks relationship cycles; `max_depth` bounds runaway
recursion. Both default to fail-closed (return False / not-matched).
"""

from __future__ import annotations

from .model import (
    AuthorizationModel,
    ComputedUserset,
    Exclusion,
    Intersection,
    Rewrite,
    This,
    TupleToUserset,
    Union,
)
from .store import TupleStore
from .types import TraceStep, Tuple

DEFAULT_MAX_DEPTH = 25

# Upper bound on total node resolutions in a single check/explain. Memoization
# (below) collapses the common DAG case to O(distinct nodes); this budget is the
# fail-closed backstop for the residual case that memoization cannot cache —
# cyclic regions, where a node's result is stack-dependent and must be recomputed
# per path. Without it, a hand-crafted cyclic tuple graph could still fan out
# super-linearly. Generous enough that any legitimate model stays well under it.
DEFAULT_MAX_RESOLUTIONS = 100_000


class _Evaluator:
    def __init__(
        self,
        store: TupleStore,
        model: AuthorizationModel | None,
        namespace: str,
        max_depth: int,
        collect_trace: bool,
        max_resolutions: int = DEFAULT_MAX_RESOLUTIONS,
    ) -> None:
        self.store = store
        self.model = model
        self.namespace = namespace
        self.max_depth = max_depth
        self.collect_trace = collect_trace
        self.max_resolutions = max_resolutions
        self.trace: list[TraceStep] = []
        # Per-request memo of node results, keyed on
        # (object_type, object_id, relation, subject_type, subject_id, depth).
        # SOUNDNESS, two dimensions:
        #  - `visited` (cycles): a result is cached only when its entire subtree
        #    was evaluated WITHOUT a cycle cutoff (tracked via `_cutoffs`). A
        #    cutoff returns False because the node is already on the current
        #    recursion stack — that False is visited-dependent (the same node
        #    reached by a different, non-cyclic path could be True), so it must
        #    NOT be cached. Cutoff-free subtrees are visited-independent.
        #  - `depth` (the max_depth bound): a result can also depend on the
        #    remaining depth budget (a grant just past the bound makes a node
        #    False when reached deep but True when reached shallow). `depth` is
        #    therefore part of the key, so a cached value is only ever reused at
        #    the exact depth it was computed at — identical to a fresh walk.
        # Disabled entirely while collecting a trace, since explain must re-walk
        # every node to produce a complete trace.
        self._memo: dict[tuple, bool] = {}
        self._cutoffs = 0
        self._resolutions = 0

    def _log(self, depth: int, step: str, kind: str, matched: bool) -> None:
        if self.collect_trace:
            self.trace.append(TraceStep(depth=depth, step=step, kind=kind, matched=matched))

    async def check(
        self,
        *,
        object_type: str,
        object_id: str,
        relation: str,
        subject_type: str,
        subject_id: str,
        depth: int,
        visited: frozenset[tuple],
    ) -> bool:
        key = (object_type, object_id, relation, subject_type, subject_id)
        # The memo is keyed on the node AND the current depth: a node's result is
        # depth-dependent because the depth bound is sensitive to remaining budget
        # (the same node reached deeper has fewer hops left and may resolve
        # differently). Pinning depth makes a cached value identical to a fresh
        # bounded computation, so the memo is a pure optimization (no behaviour
        # change vs an unmemoized walk).
        memo_key = (object_type, object_id, relation, subject_type, subject_id, depth)
        if depth > self.max_depth:
            self._log(depth, f"max depth {self.max_depth} exceeded", "direct", False)
            return False
        if key in visited:
            # On the current recursion stack: a cycle. Fail closed AND record
            # that a stack-dependent cutoff occurred, so no ancestor caches a
            # result that this cutoff influenced (see `_memo` soundness note).
            self._cutoffs += 1
            self._log(depth, f"cycle on {object_type}:{object_id}#{relation}", "direct", False)
            return False
        # Memo fast-path (never while tracing — explain needs the full walk).
        if not self.collect_trace and memo_key in self._memo:
            return self._memo[memo_key]
        # Fail-closed work budget: bounds the residual non-cacheable (cyclic) case.
        self._resolutions += 1
        if self._resolutions > self.max_resolutions:
            self._log(
                depth, f"resolution budget {self.max_resolutions} exceeded", "direct", False
            )
            return False
        visited = visited | {key}
        cutoffs_before = self._cutoffs

        if self.model is None:
            # Model-free mode (e.g. embedded, no schema loaded): a direct tuple
            # on this relation grants. No type constraints to enforce.
            rewrite: Rewrite = This()
        else:
            rewrite = self.model.relation(object_type, relation)
            if rewrite is None:
                # Relation not declared in the model -> fail closed. The model is
                # a safety boundary: a raw tuple on an undeclared relation must
                # NOT grant access.
                self._log(
                    depth,
                    f"relation {object_type}#{relation} undeclared in model",
                    "direct",
                    False,
                )
                return False

        result = await self._eval(
            rewrite,
            object_type=object_type,
            object_id=object_id,
            relation=relation,
            subject_type=subject_type,
            subject_id=subject_id,
            depth=depth,
            visited=visited,
        )
        # Cache only when this node's whole subtree was cycle-clean: no cutoff
        # was recorded while evaluating it, so the result is independent of the
        # `visited` set (the depth dimension is already pinned in memo_key).
        if not self.collect_trace and self._cutoffs == cutoffs_before:
            self._memo[memo_key] = result
        return result

    async def _eval(
        self,
        rewrite: Rewrite,
        *,
        object_type: str,
        object_id: str,
        relation: str,
        subject_type: str,
        subject_id: str,
        depth: int,
        visited: frozenset[tuple],
    ) -> bool:
        if isinstance(rewrite, This):
            return await self._eval_this(
                object_type=object_type,
                object_id=object_id,
                relation=relation,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth,
                visited=visited,
                assignable=rewrite.directly_assignable,
            )

        if isinstance(rewrite, ComputedUserset):
            self._log(depth, f"computed: {object_type}:{object_id}#{rewrite.relation}", "computed", False)
            return await self.check(
                object_type=object_type,
                object_id=object_id,
                relation=rewrite.relation,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth + 1,
                visited=visited,
            )

        if isinstance(rewrite, TupleToUserset):
            return await self._eval_ttu(
                rewrite,
                object_type=object_type,
                object_id=object_id,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth,
                visited=visited,
            )

        if isinstance(rewrite, Union):
            for child in rewrite.children:
                if await self._eval(
                    child,
                    object_type=object_type,
                    object_id=object_id,
                    relation=relation,
                    subject_type=subject_type,
                    subject_id=subject_id,
                    depth=depth,
                    visited=visited,
                ):
                    return True
            return False

        if isinstance(rewrite, Intersection):
            for child in rewrite.children:
                if not await self._eval(
                    child,
                    object_type=object_type,
                    object_id=object_id,
                    relation=relation,
                    subject_type=subject_type,
                    subject_id=subject_id,
                    depth=depth,
                    visited=visited,
                ):
                    return False
            return True

        if isinstance(rewrite, Exclusion):
            base_ok = await self._eval(
                rewrite.base,
                object_type=object_type,
                object_id=object_id,
                relation=relation,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth,
                visited=visited,
            )
            if not base_ok:
                return False
            sub_ok = await self._eval(
                rewrite.subtract,
                object_type=object_type,
                object_id=object_id,
                relation=relation,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth,
                visited=visited,
            )
            self._log(depth, "exclusion: base and not subtract", "computed", base_ok and not sub_ok)
            return base_ok and not sub_ok

        return False

    async def _eval_this(
        self,
        *,
        object_type: str,
        object_id: str,
        relation: str,
        subject_type: str,
        subject_id: str,
        depth: int,
        visited: frozenset[tuple],
        assignable: tuple[str, ...],
    ) -> bool:
        # When a model is loaded, the relation's declared assignable subject types
        # are enforced: a tuple whose subject type/userset isn't declared
        # assignable is ignored (it must not grant). Model-free mode skips this.
        enforce = self.model is not None
        tuples = await self.store.list_for_object(
            object_type=object_type,
            object_id=object_id,
            relation=relation,
            namespace=self.namespace,
        )
        # 1) direct match
        for t in tuples:
            if (
                t.subject_relation is None
                and t.subject_type == subject_type
                and t.subject_id == subject_id
            ):
                if enforce and subject_type not in assignable:
                    self._log(
                        depth,
                        f"tuple {object_type}:{object_id}#{relation}@{subject_type}:{subject_id} "
                        f"ignored: {subject_type} not assignable to {relation}",
                        "direct",
                        False,
                    )
                    continue
                self._log(
                    depth,
                    f"direct tuple {object_type}:{object_id}#{relation}@{subject_type}:{subject_id}",
                    "direct",
                    True,
                )
                return True
        # 2) userset subjects (e.g. group:eng#member) — expand and recurse
        for t in tuples:
            if t.subject_relation is None:
                continue
            if enforce and f"{t.subject_type}#{t.subject_relation}" not in assignable:
                self._log(
                    depth,
                    f"userset {t.subject_type}:{t.subject_id}#{t.subject_relation} ignored: "
                    f"not assignable to {relation}",
                    "userset",
                    False,
                )
                continue
            self._log(
                depth,
                f"expand userset {t.subject_type}:{t.subject_id}#{t.subject_relation}",
                "userset",
                False,
            )
            if await self.check(
                object_type=t.subject_type,
                object_id=t.subject_id,
                relation=t.subject_relation,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth + 1,
                visited=visited,
            ):
                return True
        self._log(
            depth,
            f"no direct/userset tuple for {object_type}:{object_id}#{relation}",
            "direct",
            False,
        )
        return False

    async def _eval_ttu(
        self,
        rewrite: TupleToUserset,
        *,
        object_type: str,
        object_id: str,
        subject_type: str,
        subject_id: str,
        depth: int,
        visited: frozenset[tuple],
    ) -> bool:
        # Hop the tupleset relation to find related objects (e.g. parent folders),
        # then check `computed` on each related object.
        related: list[Tuple] = await self.store.list_for_object(
            object_type=object_type,
            object_id=object_id,
            relation=rewrite.tupleset,
            namespace=self.namespace,
        )
        for t in related:
            self._log(
                depth,
                f"tuple_to_userset via {rewrite.tupleset} -> "
                f"{t.subject_type}:{t.subject_id}#{rewrite.computed}",
                "tuple_to_userset",
                False,
            )
            if await self.check(
                object_type=t.subject_type,
                object_id=t.subject_id,
                relation=rewrite.computed,
                subject_type=subject_type,
                subject_id=subject_id,
                depth=depth + 1,
                visited=visited,
            ):
                return True
        return False


async def check_relation(
    store: TupleStore,
    model: AuthorizationModel | None,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
    namespace: str = "default",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_resolutions: int = DEFAULT_MAX_RESOLUTIONS,
) -> bool:
    ev = _Evaluator(
        store, model, namespace, max_depth, collect_trace=False,
        max_resolutions=max_resolutions,
    )
    return await ev.check(
        object_type=object_type,
        object_id=object_id,
        relation=relation,
        subject_type=subject_type,
        subject_id=subject_id,
        depth=0,
        visited=frozenset(),
    )


async def explain_relation(
    store: TupleStore,
    model: AuthorizationModel | None,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
    namespace: str = "default",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_resolutions: int = DEFAULT_MAX_RESOLUTIONS,
) -> tuple[bool, list[TraceStep]]:
    ev = _Evaluator(
        store, model, namespace, max_depth, collect_trace=True,
        max_resolutions=max_resolutions,
    )
    allowed = await ev.check(
        object_type=object_type,
        object_id=object_id,
        relation=relation,
        subject_type=subject_type,
        subject_id=subject_id,
        depth=0,
        visited=frozenset(),
    )
    return allowed, ev.trace
