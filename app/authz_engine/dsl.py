"""Parse and serialize the relationship-modeling DSL.

Example model::

    model
      schema 1.1
    type user
    type group
      relations
        define member: [user, group#member]
    type folder
      relations
        define viewer: [user]
    type document
      relations
        define parent: [folder]
        define owner: [user]
        define editor: [user, group#member] or owner
        define viewer: [user] or editor or viewer from parent

Relation-expression grammar (one operator class per definition, relationship-modeling):
  term                       a single source
  term or term or ...        Union
  term and term and ...      Intersection
  term but not term          Exclusion
where a term is one of:
  [typeA, typeB#rel]         This  (directly-assignable subject types)
  relation                   ComputedUserset
  relation from tupleset     TupleToUserset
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
    TypeModel,
    Union,
)


class DSLParseError(ValueError):
    pass


def _strip_comment(line: str) -> str:
    # '#' is the userset separator (group#member), NOT a mid-line comment marker.
    # Only a line whose first non-whitespace char is '#' is a comment.
    return "" if line.lstrip().startswith("#") else line


def _parse_term(term: str) -> Rewrite:
    term = term.strip()
    if not term:
        raise DSLParseError("empty relation term")
    if term.startswith("[") and term.endswith("]"):
        inner = term[1:-1].strip()
        if not inner:
            return This(())
        parts = tuple(p.strip() for p in inner.split(",") if p.strip())
        return This(parts)
    if " from " in term:
        left, right = term.split(" from ", 1)
        return TupleToUserset(tupleset=right.strip(), computed=left.strip())
    return ComputedUserset(term)


def _parse_expr(expr: str) -> Rewrite:
    expr = expr.strip()
    has_butnot = " but not " in expr
    has_or = " or " in expr
    has_and = " and " in expr
    # this DSL forbids mixing operator classes in one definition (no precedence /
    # parens). Mixing here would silently mis-parse (a fragment like "b and c"
    # becoming a relation literally named "b and c"), so reject it loudly.
    if (has_butnot + has_or + has_and) > 1:
        raise DSLParseError(
            f"cannot mix 'or' / 'and' / 'but not' in one relation definition: {expr!r}. "
            "Split it into separate relations (the DSL has no operator precedence)."
        )
    if has_butnot:
        base_s, sub_s = expr.split(" but not ", 1)
        return Exclusion(_parse_term(base_s.strip()), _parse_term(sub_s.strip()))
    if has_or:
        children = tuple(_parse_term(t.strip()) for t in expr.split(" or "))
        return Union(children) if len(children) > 1 else children[0]
    if has_and:
        children = tuple(_parse_term(t.strip()) for t in expr.split(" and "))
        return Intersection(children) if len(children) > 1 else children[0]
    return _parse_term(expr)


def parse_model(text: str) -> AuthorizationModel:
    model = AuthorizationModel()
    current: TypeModel | None = None

    for raw in text.splitlines():
        line = _strip_comment(raw).strip()
        if not line:
            continue
        if line == "model":
            continue
        if line.startswith("schema "):
            model.schema = line.split(None, 1)[1].strip()
            continue
        if line == "relations":
            continue
        if line.startswith("type "):
            name = line[len("type ") :].strip()
            if not name:
                raise DSLParseError("type with no name")
            current = TypeModel(name=name)
            model.types[name] = current
            continue
        if line.startswith("define "):
            if current is None:
                raise DSLParseError(f"'define' outside a type: {line!r}")
            body = line[len("define ") :]
            if ":" not in body:
                raise DSLParseError(f"relation missing ':' — {line!r}")
            rel_name, expr = body.split(":", 1)
            current.relations[rel_name.strip()] = _parse_expr(expr.strip())
            continue
        raise DSLParseError(f"unrecognized line: {line!r}")

    return model


# --- Serialization back to DSL text -----------------------------------------


def _term_to_dsl(rw: Rewrite) -> str:
    if isinstance(rw, This):
        return "[" + ", ".join(rw.directly_assignable) + "]"
    if isinstance(rw, ComputedUserset):
        return rw.relation
    if isinstance(rw, TupleToUserset):
        return f"{rw.computed} from {rw.tupleset}"
    if isinstance(rw, Union):
        return " or ".join(_term_to_dsl(c) for c in rw.children)
    if isinstance(rw, Intersection):
        return " and ".join(_term_to_dsl(c) for c in rw.children)
    if isinstance(rw, Exclusion):
        return f"{_term_to_dsl(rw.base)} but not {_term_to_dsl(rw.subtract)}"
    raise DSLParseError(f"cannot serialize {rw!r}")


def to_dsl(model: AuthorizationModel) -> str:
    lines = ["model", f"  schema {model.schema}"]
    for type_name, tm in model.types.items():
        lines.append(f"type {type_name}")
        if tm.relations:
            lines.append("  relations")
            for rel_name, rw in tm.relations.items():
                lines.append(f"    define {rel_name}: {_term_to_dsl(rw)}")
    return "\n".join(lines) + "\n"
