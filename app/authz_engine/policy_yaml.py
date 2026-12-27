"""Load ABAC policies from YAML or JSON into the dict shape `abac.py` expects.

A policy file is either a single policy mapping or a list under a top-level
``policies:`` key. Each policy is validated for the required fields and the
condition tree is shallow-checked for known combinators/operators.

Requires the ``yaml`` extra for YAML; JSON works with the stdlib alone.
"""

from __future__ import annotations

import json
from typing import Any

_VALID_EFFECTS = {"allow", "deny"}
_VALID_OPS = {
    "eq", "ne", "gt", "gte", "lt", "lte", "in", "nin", "contains",
    "startswith", "endswith", "exists", "ip_in", "time_between",
}
_COMBINATORS = {"all", "any", "not"}

# Bound condition-tree nesting to prevent a deeply-nested payload from exhausting
# the Python recursion stack (a per-request DoS). Kept below the per-request async
# stack budget so the cap fires (a clean validation error) before a real
# RecursionError. Far deeper than any real policy needs.
MAX_CONDITION_DEPTH = 32


class PolicyValidationError(ValueError):
    pass


def _validate_condition(cond: Any, path: str = "condition", depth: int = 0) -> None:
    if cond is None:
        return
    if depth > MAX_CONDITION_DEPTH:
        raise PolicyValidationError(
            f"{path}: condition nesting exceeds the maximum depth of {MAX_CONDITION_DEPTH}"
        )
    if not isinstance(cond, dict):
        raise PolicyValidationError(f"{path} must be a mapping, got {type(cond).__name__}")
    combinator = _COMBINATORS & set(cond)
    if combinator:
        if len(cond) != 1:
            raise PolicyValidationError(f"{path}: combinator must be the only key")
        key = next(iter(combinator))
        if key == "not":
            _validate_condition(cond[key], f"{path}.not", depth + 1)
        else:
            if not isinstance(cond[key], list):
                raise PolicyValidationError(f"{path}.{key} must be a list")
            for i, c in enumerate(cond[key]):
                _validate_condition(c, f"{path}.{key}[{i}]", depth + 1)
        return
    # leaf
    if "attr" not in cond:
        raise PolicyValidationError(f"{path}: leaf condition needs 'attr'")
    op = cond.get("op", "eq")
    if op not in _VALID_OPS:
        raise PolicyValidationError(f"{path}: unknown op {op!r}")


def validate_policy(policy: dict) -> dict:
    if not isinstance(policy, dict):
        raise PolicyValidationError("policy must be a mapping")
    if not policy.get("id"):
        raise PolicyValidationError("policy needs a non-empty 'id'")
    effect = policy.get("effect", "allow")
    if effect not in _VALID_EFFECTS:
        raise PolicyValidationError(f"effect must be one of {_VALID_EFFECTS}, got {effect!r}")
    actions = policy.get("actions", ["*"])
    if not isinstance(actions, list) or not actions:
        raise PolicyValidationError("actions must be a non-empty list")
    condition = policy.get("condition")
    _validate_condition(condition)
    # Guard the allow-all footgun: an ALLOW policy that matches every resource and
    # every action with no condition grants everything. Require it to be scoped by
    # at least one of: a concrete resource, specific actions, or a condition.
    if effect == "allow" and not condition:
        resource = policy.get("resource", "*")
        if resource == "*" and "*" in actions:
            raise PolicyValidationError(
                f"allow policy {policy['id']!r} is unscoped (resource '*' + actions ['*'] + no "
                "condition) — this grants everything. Scope it with a concrete resource, "
                "specific actions, or a condition."
            )
    return policy


def loads(text: str, *, fmt: str = "auto") -> list[dict]:
    """Parse policy text into a validated list of policy dicts."""
    data: Any
    if fmt == "json" or (fmt == "auto" and text.lstrip().startswith(("{", "["))):
        data = json.loads(text)
    else:
        try:
            import yaml  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise PolicyValidationError(
                "PyYAML is required to parse YAML policies (pip install PyYAML)"
            ) from exc
        data = yaml.safe_load(text)

    if isinstance(data, dict) and "policies" in data:
        items = data["policies"]
    elif isinstance(data, list):
        items = data
    else:
        items = [data]
    return [validate_policy(p) for p in items]
