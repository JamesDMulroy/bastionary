"""Model review before publishing: diff two models and replay what access changes.

``diff(a, b)`` compares two models (as ``AuthorizationModel.to_dict()``) type by
type and relation by relation, and labels each changed relation *widened*,
*narrowed* or *changed*. The label is a review hint read from the rewrite tree.
It is not proof.

``access_impact`` is the proof. It loads the namespace's live tuples, builds
the (subject, relation, object) checks that a changed relation could answer
differently, and runs each against both models on throwaway in-memory stores.
The live store is only read. Every step is capped so a large tenant costs a
bounded amount of work, and the answer says when a cap cut it short.

Only the relationship graph is replayed. Attribute policies need a request's
context to evaluate, and a model change cannot alter them.
"""
from __future__ import annotations

from authz_engine.engine import AuthorizationEngine
from authz_engine.model import AuthorizationModel
from authz_engine.store import InMemoryStore

MAX_TUPLES = 5000    # live tuples loaded for the replay
MAX_CHECKS = 3000    # candidate decisions evaluated
MAX_CHANGES = 500    # changed decisions returned, gained first


def _grant_sources(rw: dict, negate: bool = False) -> tuple[set, set, bool]:
    """(grant sources, exclusion sources, has_intersection) of one rewrite.

    A source is a stable label: an assignable type (``user``, ``group#member``),
    a computed relation (``rel:<name>``) or a tuple-to-userset
    (``ttu:<tupleset>-><computed>``). The subtracted side of an exclusion
    counts as an exclusion source.
    """
    pos: set = set()
    neg: set = set()
    inter = False
    kind = rw.get("type")
    target = neg if negate else pos
    if kind == "this":
        target.update(rw.get("directly_assignable") or [])
    elif kind == "computed":
        target.add(f"rel:{rw.get('relation')}")
    elif kind == "tuple_to_userset":
        target.add(f"ttu:{rw.get('tupleset')}->{rw.get('computed')}")
    elif kind in ("union", "intersection"):
        inter = kind == "intersection"
        for child in rw.get("children") or []:
            p, n, i = _grant_sources(child, negate)
            pos |= p
            neg |= n
            inter = inter or i
    elif kind == "exclusion":
        for part, flip in ((rw.get("base") or {}, negate), (rw.get("subtract") or {}, not negate)):
            p, n, i = _grant_sources(part, flip)
            pos |= p
            neg |= n
            inter = inter or i
    return pos, neg, inter


def _classify(relation: str, a_rw: dict, b_rw: dict) -> dict:
    a_pos, a_neg, a_int = _grant_sources(a_rw)
    b_pos, b_neg, b_int = _grant_sources(b_rw)
    added = sorted((b_pos - a_pos) | {f"-{x}" for x in a_neg - b_neg})
    removed = sorted((a_pos - b_pos) | {f"-{x}" for x in b_neg - a_neg})
    widens = bool(b_pos - a_pos) or bool(a_neg - b_neg)
    narrows = bool(a_pos - b_pos) or bool(b_neg - a_neg)
    if a_int or b_int or widens == narrows:
        impact = "changed"   # an intersection inverts the meaning; mixed edits too
    else:
        impact = "widened" if widens else "narrowed"
    return {"relation": relation, "impact": impact, "added": added, "removed": removed}


def diff(a: dict, b: dict) -> dict:
    a_types = a.get("types") or {}
    b_types = b.get("types") or {}
    out = {"types_added": sorted(set(b_types) - set(a_types)),
           "types_removed": sorted(set(a_types) - set(b_types)),
           "relations_added": [], "relations_removed": [],
           "relations_changed": [], "relations_impact": []}
    for t in sorted(set(a_types) & set(b_types)):
        a_rel, b_rel = a_types[t] or {}, b_types[t] or {}
        out["relations_added"] += [f"{t}.{r}" for r in sorted(set(b_rel) - set(a_rel))]
        out["relations_removed"] += [f"{t}.{r}" for r in sorted(set(a_rel) - set(b_rel))]
        for r in sorted(set(a_rel) & set(b_rel)):
            if a_rel[r] != b_rel[r]:
                out["relations_changed"].append(f"{t}.{r}")
                out["relations_impact"].append(_classify(f"{t}.{r}", a_rel[r], b_rel[r]))
    return out


def _changed_pairs(d: dict) -> list[tuple[str, str]]:
    """(type, relation) pairs that can answer differently. A removed relation
    can lose access (undeclared denies); an added one can only gain it."""
    names = d["relations_changed"] + d["relations_added"] + d["relations_removed"]
    return sorted({tuple(n.split(".", 1)) for n in names if "." in n})


async def _engine(namespace: str, model: AuthorizationModel, tuples: list) -> AuthorizationEngine:
    store = InMemoryStore()
    for t in tuples:
        await store.write(t)
    await store.put_model(namespace, model)
    return AuthorizationEngine(store)


async def access_impact(store, namespace: str, model_a: AuthorizationModel,
                        model_b: AuthorizationModel) -> dict:
    tuples = await store.query(namespace=namespace, limit=MAX_TUPLES + 1)
    truncated = len(tuples) > MAX_TUPLES
    tuples = tuples[:MAX_TUPLES]
    pairs = _changed_pairs(diff(model_a.to_dict(), model_b.to_dict()))

    objects: dict[str, set[str]] = {}
    subjects: set[str] = set()
    for t in tuples:
        objects.setdefault(t.object_type, set()).add(t.object_id)
        # A userset (group:eng#member) or a wildcard is not a principal to check.
        if t.subject_relation is None and t.subject_id != "*":
            subjects.add(f"{t.subject_type}:{t.subject_id}")
    ordered = sorted(subjects)
    total = sum(len(objects.get(t, ())) * len(ordered) for t, _ in pairs)

    candidates: list[tuple[str, str, str, str]] = []
    for t, rel in pairs:
        for oid in sorted(objects.get(t, ())):
            room = MAX_CHECKS - len(candidates)
            if room <= 0:
                break
            candidates += [(subj, t, rel, f"{t}:{oid}") for subj in ordered[:room]]
    truncated = truncated or len(candidates) < total

    gained: list[dict] = []
    lost: list[dict] = []
    n_gained = n_lost = 0
    if candidates:
        eng_a = await _engine(namespace, model_a, tuples)
        eng_b = await _engine(namespace, model_b, tuples)
        for subj, t, rel, resource in candidates:
            kw = {"subject": subj, "action": rel, "resource": resource, "namespace": namespace}
            before = (await eng_a.check(**kw)).allowed
            after = (await eng_b.check(**kw)).allowed
            if before == after:
                continue
            row = {"subject": subj, "relation": f"{t}.{rel}", "resource": resource,
                   "before": "allow" if before else "deny", "after": "allow" if after else "deny"}
            if after:
                n_gained += 1
                if len(gained) < MAX_CHANGES:
                    gained.append(row)
            else:
                n_lost += 1
                if len(lost) < MAX_CHANGES:
                    lost.append(row)
    changes = (gained + lost)[:MAX_CHANGES]
    return {"checked": len(candidates), "candidates_total": total,
            "tuples_loaded": len(tuples), "truncated": truncated,
            "gained": n_gained, "lost": n_lost, "changes": changes,
            "changes_truncated": n_gained + n_lost > len(changes)}
