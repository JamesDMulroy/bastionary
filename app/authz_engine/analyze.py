"""Static analysis of an authorization model + its policies.

This is a security-review differentiator: surface authoring mistakes that a model
parses fine with but that silently misbehave at check time — dangling references,
pure-computed relation cycles that can never grant, shadowed `allow` policies a
broader `deny` overrides, and the blast radius of catch-all denials.

PURE: this module imports NO config and NO SQLAlchemy. It works only on the
in-memory :class:`AuthorizationModel` AST and plain policy dicts. The service
layer loads those and calls :func:`analyze_model`.

Conservative by design: an `error` finding must be provable from the model alone
(no false positives). Anything ambiguous is downgraded to `warning`/`info`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .model import (
    AuthorizationModel,
    ComputedUserset,
    Exclusion,
    Intersection,
    This,
    TupleToUserset,
    Union,
    validate_references,
)

# Severity ordering for stable error -> warning -> info sorting.
_SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


@dataclass(frozen=True)
class Finding:
    """A single static-analysis result.

    ``code`` is a stable machine-readable identifier (one per distinct check);
    ``location`` points at the model element (``type#relation``) or policy id.
    """

    severity: str  # "error" | "warning" | "info"
    code: str
    message: str
    location: str

    def to_dict(self) -> dict[str, str]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "location": self.location,
        }


# --- model checks -----------------------------------------------------------


def _check_dangling_references(model: AuthorizationModel) -> list[Finding]:
    """`dangling-reference` (error) — wrap the engine's reference validator."""
    findings: list[Finding] = []
    for err in validate_references(model):
        # validate_references returns "type#relation: message"; split the location.
        location, _, message = err.partition(": ")
        findings.append(
            Finding(
                severity="error",
                code="dangling-reference",
                message=message or err,
                location=location or "model",
            )
        )
    return findings


def _computed_targets(rw: Any) -> set[str]:
    """Same-type relation names this rewrite reaches PURELY via computed-userset
    edges (ComputedUserset / Union / Intersection / Exclusion).

    `This` and `TupleToUserset` are deliberately NOT followed: they are the edges
    that break a cycle (a direct tuple, or a hop to a *different* object), so a
    chain that passes through one is not a pure-computed cycle. Their presence at
    a node means that node has a grant path independent of the computed chain.
    """
    targets: set[str] = set()
    if isinstance(rw, ComputedUserset):
        targets.add(rw.relation)
    elif isinstance(rw, (Union, Intersection)):
        for c in rw.children:
            targets |= _computed_targets(c)
    elif isinstance(rw, Exclusion):
        targets |= _computed_targets(rw.base)
        targets |= _computed_targets(rw.subtract)
    # This / TupleToUserset contribute no pure-computed edge.
    return targets


def _has_grounding_edge(rw: Any) -> bool:
    """True if this rewrite contains ANY This or TupleToUserset edge — a path that
    can terminate the computed chain (direct assignment or a cross-object hop)."""
    if isinstance(rw, (This, TupleToUserset)):
        return True
    if isinstance(rw, Union):
        return any(_has_grounding_edge(c) for c in rw.children)
    if isinstance(rw, Intersection):
        return any(_has_grounding_edge(c) for c in rw.children)
    if isinstance(rw, Exclusion):
        return _has_grounding_edge(rw.base) or _has_grounding_edge(rw.subtract)
    return False


def _check_computed_cycles(model: AuthorizationModel) -> list[Finding]:
    """`computed-userset-cycle` (error) — a relation whose computed-userset chain
    cycles back to itself with NO grounding (This/TupleToUserset) edge anywhere on
    the cycle. Such a relation can never grant; it only relies on max_depth to
    terminate. Detected via DFS over the per-type computed-userset graph.

    Conservative: a cycle is flagged only when EVERY relation on it lacks a
    grounding edge (so we can prove no assignment ever satisfies it).
    """
    findings: list[Finding] = []
    seen_cycles: set[frozenset[str]] = set()
    WHITE, GREY, BLACK = 0, 1, 2

    for type_name, tm in model.types.items():
        # Build the pure-computed adjacency for this type, and note which relations
        # have a grounding edge (and thus break any cycle they sit on).
        edges: dict[str, set[str]] = {}
        grounded: dict[str, bool] = {}
        for rel_name, rw in tm.relations.items():
            edges[rel_name] = {
                t for t in _computed_targets(rw) if t in tm.relations
            }
            grounded[rel_name] = _has_grounding_edge(rw)

        # DFS detecting back-edges; reconstruct the cycle from the active path.
        color = {r: WHITE for r in edges}

        # Bind this type's state as defaults so the closure never reads a later
        # loop iteration's values.
        def dfs(
            start: str,
            path: list[str],
            color: dict[str, int] = color,
            edges: dict[str, set[str]] = edges,
            grounded: dict[str, bool] = grounded,
            type_name: str = type_name,
        ) -> None:
            color[start] = GREY
            path.append(start)
            for nxt in edges.get(start, ()):
                if color.get(nxt) == GREY and nxt in path:
                    cycle = path[path.index(nxt):]
                    # Only flag a PROVABLE pure-computed cycle: no relation on it
                    # has a grounding (This/TupleToUserset) escape edge.
                    if any(grounded.get(r, False) for r in cycle):
                        continue
                    key = frozenset(cycle)
                    if key in seen_cycles:
                        continue
                    seen_cycles.add(key)
                    findings.append(
                        Finding(
                            severity="error",
                            code="computed-userset-cycle",
                            message=(
                                "computed-userset chain cycles ("
                                + " -> ".join(cycle + [nxt])
                                + ") with no direct or tuple-to-userset edge to "
                                "ground it; this relation can never grant access"
                            ),
                            location=f"{type_name}#{cycle[0]}",
                        )
                    )
                elif color.get(nxt) == WHITE:
                    dfs(nxt, path, color, edges, grounded, type_name)
            path.pop()
            color[start] = BLACK

        for rel_name in edges:
            if color[rel_name] == WHITE:
                dfs(rel_name, [])

    return findings


def _check_unreferenced_relations(model: AuthorizationModel) -> list[Finding]:
    """`unreferenced-relation` (info) — a relation never referenced by another
    relation in its own type. Usually an intended API entry-point (the relation
    you actually call `check` against), so info-only, never a warning."""
    findings: list[Finding] = []
    for type_name, tm in model.types.items():
        referenced: set[str] = set()
        for rw in tm.relations.values():
            referenced |= _referenced_relations(rw)
        for rel_name in tm.relations:
            if rel_name not in referenced:
                findings.append(
                    Finding(
                        severity="info",
                        code="unreferenced-relation",
                        message=(
                            "relation is not referenced by any other relation on "
                            "this type (typically an intended check entry-point)"
                        ),
                        location=f"{type_name}#{rel_name}",
                    )
                )
    return findings


def _referenced_relations(rw: Any) -> set[str]:
    """Same-type relation names this rewrite references through ANY edge kind
    (computed, or the tupleset side of tuple-to-userset)."""
    refs: set[str] = set()
    if isinstance(rw, ComputedUserset):
        refs.add(rw.relation)
    elif isinstance(rw, TupleToUserset):
        # `computed from tupleset`: the tupleset is a relation on THIS type.
        refs.add(rw.tupleset)
    elif isinstance(rw, (Union, Intersection)):
        for c in rw.children:
            refs |= _referenced_relations(c)
    elif isinstance(rw, Exclusion):
        refs |= _referenced_relations(rw.base)
        refs |= _referenced_relations(rw.subtract)
    return refs


# --- policy checks ----------------------------------------------------------


def _norm_actions(policy: dict) -> set[str]:
    acts = policy.get("actions") or []
    if isinstance(acts, str):
        acts = [acts]
    return set(acts)


def _resource_covers(broad: str, narrow: str) -> bool:
    """Does policy resource `broad` cover `narrow`?

    "*" covers everything. A bare type ("document") covers that type and any
    instance of it ("document:42"). An exact resource covers only itself.
    """
    if broad == "*":
        return True
    if broad == narrow:
        return True
    # bare-type covers "type:id"
    return bool(":" not in broad and narrow.split(":", 1)[0] == broad)


def _actions_cover(broad: set[str], narrow: set[str]) -> bool:
    """Does action set `broad` cover every action in `narrow`?"""
    if "*" in broad:
        return True
    return narrow.issubset(broad)


def _check_policies(policies: list[dict]) -> list[Finding]:
    findings: list[Finding] = []
    allows = [p for p in policies if p.get("effect") == "allow"]
    denies = [p for p in policies if p.get("effect") == "deny"]

    # `catch-all-deny` (info) — a deny on resource "*" with "*"/all actions.
    for p in denies:
        if p.get("resource") == "*" and "*" in _norm_actions(p):
            findings.append(
                Finding(
                    severity="info",
                    code="catch-all-deny",
                    message=(
                        "deny matches every resource and action; this denies the "
                        "entire namespace (verify the blast radius is intended)"
                    ),
                    location=str(p.get("id", "<policy>")),
                )
            )

    # `policy-shadowed-allow` (warning) — an allow fully covered by a broader deny
    # (deny overrides allow, so the allow can never take effect).
    for a in allows:
        a_res = a.get("resource", "")
        a_acts = _norm_actions(a)
        for d in denies:
            if _resource_covers(d.get("resource", ""), a_res) and _actions_cover(
                _norm_actions(d), a_acts
            ):
                findings.append(
                    Finding(
                        severity="warning",
                        code="policy-shadowed-allow",
                        message=(
                            f"allow is fully shadowed by deny "
                            f"'{d.get('id', '<deny>')}' (deny overrides allow, so "
                            f"this allow can never take effect)"
                        ),
                        location=str(a.get("id", "<policy>")),
                    )
                )
                break  # one shadowing deny is enough

    # `policy-conflict` (info) — two policies on the SAME (resource, action) with
    # opposite effect. Deny wins by design; surface it.
    reported: set[frozenset[str]] = set()
    for a in allows:
        a_res = a.get("resource", "")
        a_acts = _norm_actions(a)
        for d in denies:
            if d.get("resource", "") != a_res:
                continue
            shared = a_acts & _norm_actions(d)
            if "*" in a_acts or "*" in _norm_actions(d) or shared:
                pair = frozenset({str(a.get("id", "<allow>")), str(d.get("id", "<deny>"))})
                if pair in reported:
                    continue
                reported.add(pair)
                findings.append(
                    Finding(
                        severity="info",
                        code="policy-conflict",
                        message=(
                            f"allow '{a.get('id', '<allow>')}' and deny "
                            f"'{d.get('id', '<deny>')}' overlap on the same resource "
                            f"and action(s); deny takes precedence"
                        ),
                        location=str(a.get("id", "<policy>")),
                    )
                )
    return findings


# --- entry point ------------------------------------------------------------


def analyze_model(
    model: AuthorizationModel,
    policies: list[dict] | None = None,
) -> list[Finding]:
    """Run every static check over a model and (optionally) its policies.

    Returns findings ordered error -> warning -> info, then by code/location for a
    stable, deterministic result.
    """
    findings: list[Finding] = []
    findings += _check_dangling_references(model)
    findings += _check_computed_cycles(model)
    findings += _check_unreferenced_relations(model)
    if policies:
        findings += _check_policies(policies)

    findings.sort(
        key=lambda f: (_SEVERITY_ORDER.get(f.severity, 99), f.code, f.location)
    )
    return findings
