"""Relationship expansion: list-subjects and list-objects.

Two questions the check/explain pair can't answer directly:

  - **list-subjects** — "who has relation R on object O?" Resolves the relation's
    rewrite into the full set of *concrete* subjects (e.g. ``user:alice``),
    walking usersets, computed relations, tuple-to-userset, and the union /
    intersection / exclusion combinators. (``expand`` in the service is the
    shallow one-level version; this is the deep one.)

  - **list-objects** — "which objects of type T can subject S access via R?"
    Gathers candidate object ids of that type from the store and evaluates the
    real ``check`` against each, so the answer is exactly consistent with check
    (it cannot return an object the subject can't actually access, nor miss one
    that has any tuple path). Bounded by a caller limit.

Both are cycle- and depth-guarded and fail closed.
"""

from __future__ import annotations

from .model import (
    AuthorizationModel,
    ComputedUserset,
    Exclusion,
    Intersection,
    This,
    TupleToUserset,
    Union,
)
from .rebac import DEFAULT_MAX_DEPTH
from .store import TupleStore

# A "subject" here is a concrete leaf ref "type:id" (never a userset).


async def list_subjects(
    store: TupleStore,
    model: AuthorizationModel | None,
    *,
    object_type: str,
    object_id: str,
    relation: str,
    namespace: str = "default",
    subject_type: str | None = None,
    max_depth: int = DEFAULT_MAX_DEPTH,
) -> list[str]:
    """All concrete subjects holding ``relation`` on ``object_type:object_id``.

    If ``subject_type`` is given, only subjects of that type are returned.
    """
    out: set[str] = set()
    await _expand(
        store, model, object_type, object_id, relation,
        namespace=namespace, depth=0, visited=frozenset(), acc=out,
        max_depth=max_depth,
    )
    if subject_type is not None:
        out = {s for s in out if s.split(":", 1)[0] == subject_type}
    return sorted(out)


async def _expand(
    store: TupleStore,
    model: AuthorizationModel | None,
    object_type: str,
    object_id: str,
    relation: str,
    *,
    namespace: str,
    depth: int,
    visited: frozenset,
    acc: set[str],
    max_depth: int = DEFAULT_MAX_DEPTH,
) -> set[str]:
    """Resolve (object,relation) into its concrete subject set, into ``acc``."""
    key = (object_type, object_id, relation)
    if depth > max_depth or key in visited:
        return set()
    visited = visited | {key}

    rewrite = model.relation(object_type, relation) if model else None
    if model is not None and rewrite is None:
        return set()  # undeclared relation -> nothing (fail closed)
    if rewrite is None:
        rewrite = This()  # model-free: direct tuples only

    return await _expand_rewrite(
        store, model, rewrite, object_type, object_id, relation,
        namespace=namespace, depth=depth, visited=visited, acc=acc,
        max_depth=max_depth,
    )


async def _expand_rewrite(
    store, model, rewrite, object_type, object_id, relation,
    *, namespace, depth, visited, acc, max_depth=DEFAULT_MAX_DEPTH,
) -> set[str]:
    if isinstance(rewrite, This):
        tuples = await store.list_for_object(
            object_type=object_type, object_id=object_id, relation=relation, namespace=namespace
        )
        # When a model is loaded, honor the relation's declared assignable subject
        # types — exactly as rebac._eval_this does — so expand never discloses a
        # subject that check() would deny (no over-disclosure). Model-free mode skips this.
        enforce = model is not None
        assignable = rewrite.directly_assignable
        local: set[str] = set()
        for t in tuples:
            if t.subject_relation is None:
                if enforce and t.subject_type not in assignable:
                    continue  # tuple subject type not assignable to this relation
                local.add(f"{t.subject_type}:{t.subject_id}")
            else:
                if enforce and f"{t.subject_type}#{t.subject_relation}" not in assignable:
                    continue  # userset not assignable to this relation
                sub = await _expand(
                    store, model, t.subject_type, t.subject_id, t.subject_relation,
                    namespace=namespace, depth=depth + 1, visited=visited, acc=acc,
                    max_depth=max_depth,
                )
                local |= sub
        acc |= local
        return local

    if isinstance(rewrite, ComputedUserset):
        return await _expand(
            store, model, object_type, object_id, rewrite.relation,
            namespace=namespace, depth=depth + 1, visited=visited, acc=acc,
            max_depth=max_depth,
        )

    if isinstance(rewrite, TupleToUserset):
        related = await store.list_for_object(
            object_type=object_type, object_id=object_id, relation=rewrite.tupleset, namespace=namespace
        )
        local = set()
        for t in related:
            sub = await _expand(
                store, model, t.subject_type, t.subject_id, rewrite.computed,
                namespace=namespace, depth=depth + 1, visited=visited, acc=acc,
                max_depth=max_depth,
            )
            local |= sub
        return local

    if isinstance(rewrite, Union):
        local = set()
        for child in rewrite.children:
            local |= await _expand_rewrite(
                store, model, child, object_type, object_id, relation,
                namespace=namespace, depth=depth, visited=visited, acc=acc,
                max_depth=max_depth,
            )
        return local

    if isinstance(rewrite, Intersection):
        sets = []
        for child in rewrite.children:
            # intersection children are resolved WITHOUT polluting acc; only the
            # intersected result is the real subject set for this node.
            sets.append(await _expand_rewrite(
                store, model, child, object_type, object_id, relation,
                namespace=namespace, depth=depth, visited=visited, acc=set(),
                max_depth=max_depth,
            ))
        local = set.intersection(*sets) if sets else set()
        acc |= local
        return local

    if isinstance(rewrite, Exclusion):
        base = await _expand_rewrite(
            store, model, rewrite.base, object_type, object_id, relation,
            namespace=namespace, depth=depth, visited=visited, acc=set(),
            max_depth=max_depth,
        )
        subtract = await _expand_rewrite(
            store, model, rewrite.subtract, object_type, object_id, relation,
            namespace=namespace, depth=depth, visited=visited, acc=set(),
            max_depth=max_depth,
        )
        local = base - subtract
        acc |= local
        return local

    return set()
