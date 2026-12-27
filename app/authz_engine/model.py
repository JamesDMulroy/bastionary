"""The authorization model: types, relations, and rewrite rules.

This is the in-memory representation that both the DSL parser (`dsl.py`) and the
JSON form produce. The engine consults it to rewrite a relation into the set of
ways a subject can hold it (direct tuples, computed usersets, tuple-to-userset,
and the boolean combinators union / intersection / exclusion).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# --- Rewrite rules (a "userset expression") ---------------------------------


@dataclass(frozen=True)
class This:
    """Direct relationship: subjects assigned by an explicit tuple.

    ``directly_assignable`` records the subject types the DSL declared as valid
    for direct assignment, e.g. ``[user, group#member]``. An entry like
    ``group#member`` means "any member of a group" (a userset).
    """

    directly_assignable: tuple[str, ...] = ()


@dataclass(frozen=True)
class ComputedUserset:
    """Another relation on the *same* object, e.g. ``owner``."""

    relation: str


@dataclass(frozen=True)
class TupleToUserset:
    """``computed from tupleset`` — e.g. ``viewer from parent``.

    Walk the ``tupleset`` relation to related objects, then check ``computed``
    on each of those objects.
    """

    tupleset: str
    computed: str


@dataclass(frozen=True)
class Union:
    children: tuple[Rewrite, ...]


@dataclass(frozen=True)
class Intersection:
    children: tuple[Rewrite, ...]


@dataclass(frozen=True)
class Exclusion:
    base: Rewrite
    subtract: Rewrite


Rewrite = This | ComputedUserset | TupleToUserset | Union | Intersection | Exclusion


# --- Model containers --------------------------------------------------------


@dataclass
class TypeModel:
    name: str
    relations: dict[str, Rewrite] = field(default_factory=dict)


@dataclass
class AuthorizationModel:
    """A complete model. ``schema`` mirrors the model schema version."""

    types: dict[str, TypeModel] = field(default_factory=dict)
    schema: str = "1.1"

    def relation(self, object_type: str, relation: str) -> Rewrite | None:
        t = self.types.get(object_type)
        if t is None:
            return None
        return t.relations.get(relation)

    def has_type(self, name: str) -> bool:
        return name in self.types

    # --- JSON form (programmatic equivalent of the DSL) ---

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "types": {
                name: {rel: _rewrite_to_dict(rw) for rel, rw in t.relations.items()}
                for name, t in self.types.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AuthorizationModel:
        model = cls(schema=data.get("schema", "1.1"))
        for type_name, rels in data.get("types", {}).items():
            tm = TypeModel(name=type_name)
            for rel_name, rw in rels.items():
                tm.relations[rel_name] = _rewrite_from_dict(rw)
            model.types[type_name] = tm
        return model


# Bound rewrite-tree nesting so a deeply-nested model (union/intersection/exclusion
# tree) cannot exhaust the Python stack on from_dict/to_dict/to_dsl — a per-request
# DoS otherwise. Kept comfortably BELOW the per-request async stack budget (which
# overflows around ~46 frames) so the cap always fires before a real RecursionError,
# at parse time, before anything is committed. Far deeper than any real model.
MAX_REWRITE_DEPTH = 32


class ModelDepthError(ValueError):
    """Raised when a model rewrite tree nests deeper than MAX_REWRITE_DEPTH."""


def _rewrite_to_dict(rw: Rewrite, _depth: int = 0) -> dict[str, Any]:
    if _depth > MAX_REWRITE_DEPTH:
        raise ModelDepthError(f"model relation nests deeper than {MAX_REWRITE_DEPTH}")
    if isinstance(rw, This):
        return {"type": "this", "directly_assignable": list(rw.directly_assignable)}
    if isinstance(rw, ComputedUserset):
        return {"type": "computed", "relation": rw.relation}
    if isinstance(rw, TupleToUserset):
        return {"type": "tuple_to_userset", "tupleset": rw.tupleset, "computed": rw.computed}
    if isinstance(rw, Union):
        return {"type": "union", "children": [_rewrite_to_dict(c, _depth + 1) for c in rw.children]}
    if isinstance(rw, Intersection):
        return {"type": "intersection", "children": [_rewrite_to_dict(c, _depth + 1) for c in rw.children]}
    if isinstance(rw, Exclusion):
        return {
            "type": "exclusion",
            "base": _rewrite_to_dict(rw.base, _depth + 1),
            "subtract": _rewrite_to_dict(rw.subtract, _depth + 1),
        }
    raise TypeError(f"unknown rewrite {rw!r}")


def validate_references(model: AuthorizationModel) -> list[str]:
    """Authoring check: every type/relation a model references must be defined.

    Catches typos (``define viewer: editr``) and dangling refs at model-author time
    instead of silently failing closed at check time. Returns a list of human-readable
    errors (empty = clean). Conservative — only flags references it can prove dangling
    (cross-type ``X from Y`` computed targets are not flagged, to avoid false positives).
    """
    errors: list[str] = []

    def relations_of(type_name: str) -> set[str]:
        t = model.types.get(type_name)
        return set(t.relations) if t else set()

    def walk(type_name: str, rel_name: str, rw: Rewrite) -> None:
        if isinstance(rw, This):
            for entry in rw.directly_assignable:
                base = entry.split("#", 1)
                if base[0] not in model.types:
                    errors.append(
                        f"{type_name}#{rel_name}: assignable type '{base[0]}' is not defined"
                    )
                elif len(base) == 2 and base[1] not in relations_of(base[0]):
                    errors.append(
                        f"{type_name}#{rel_name}: userset '{entry}' references undefined "
                        f"relation '{base[1]}' on type '{base[0]}'"
                    )
        elif isinstance(rw, ComputedUserset):
            if rw.relation not in relations_of(type_name):
                errors.append(
                    f"{type_name}#{rel_name}: references undefined relation '{rw.relation}'"
                )
        elif isinstance(rw, TupleToUserset):
            if rw.tupleset not in relations_of(type_name):
                errors.append(
                    f"{type_name}#{rel_name}: tupleset '{rw.tupleset}' is not a relation on "
                    f"'{type_name}'"
                )
        elif isinstance(rw, Union) or isinstance(rw, Intersection):
            for c in rw.children:
                walk(type_name, rel_name, c)
        elif isinstance(rw, Exclusion):
            walk(type_name, rel_name, rw.base)
            walk(type_name, rel_name, rw.subtract)

    for type_name, tm in model.types.items():
        for rel_name, rw in tm.relations.items():
            walk(type_name, rel_name, rw)
    return errors


def _rewrite_from_dict(data: dict[str, Any], _depth: int = 0) -> Rewrite:
    if _depth > MAX_REWRITE_DEPTH:
        raise ModelDepthError(f"model relation nests deeper than {MAX_REWRITE_DEPTH}")
    kind = data["type"]
    if kind == "this":
        return This(tuple(data.get("directly_assignable", ())))
    if kind == "computed":
        return ComputedUserset(data["relation"])
    if kind == "tuple_to_userset":
        return TupleToUserset(data["tupleset"], data["computed"])
    if kind == "union":
        return Union(tuple(_rewrite_from_dict(c, _depth + 1) for c in data["children"]))
    if kind == "intersection":
        return Intersection(tuple(_rewrite_from_dict(c, _depth + 1) for c in data["children"]))
    if kind == "exclusion":
        return Exclusion(
            _rewrite_from_dict(data["base"], _depth + 1),
            _rewrite_from_dict(data["subtract"], _depth + 1),
        )
    raise ValueError(f"unknown rewrite kind {kind!r}")
