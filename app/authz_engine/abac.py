"""ABAC — attribute-based policy evaluation.

Policies are plain dicts (loaded from YAML or JSON by `policy_yaml.py`). Each
policy targets a resource type + actions and carries a condition tree evaluated
against an attribute bag: ``{subject, resource, context, action}``.

Effect semantics: **deny overrides**. If any matching policy denies, the result
is DENY regardless of allows. Otherwise a matching allow grants. No match is
neutral (the combined engine treats neutral as "ABAC did not decide").

Condition operators:
  eq ne gt gte lt lte           scalar comparison
  in nin                        membership in a list value
  contains startswith endswith  string/sequence
  exists                        attribute is present and non-null
  ip_in                         IP within a CIDR (value may be a list of CIDRs)
  time_between                  "HH:MM-HH:MM" local-time window
Combinators: ``all`` (AND), ``any`` (OR), ``not`` (negate).
"""

from __future__ import annotations

import ipaddress
from datetime import datetime, time
from typing import Any

NEUTRAL = "no_match"


class ConditionEvaluationError(Exception):
    """A condition leaf could not be computed (e.g. a type-mismatched comparison)."""


def _resolve(path: str, attrs: dict[str, Any]) -> Any:
    cur: Any = attrs
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _as_time(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def _eval_leaf(cond: dict, attrs: dict[str, Any]) -> bool:
    attr = cond.get("attr")
    op = cond.get("op", "eq")
    value = cond.get("value")
    actual = _resolve(attr, attrs) if attr is not None else None

    if op == "exists":
        return actual is not None
    if op == "eq":
        return actual == value
    if op == "ne":
        return actual != value
    if op == "in":
        return actual in value if isinstance(value, (list, tuple, set)) else False
    if op == "nin":
        return actual not in value if isinstance(value, (list, tuple, set)) else True
    if op in ("gt", "gte", "lt", "lte"):
        if actual is None or value is None:
            return False
        try:
            if op == "gt":
                return actual > value
            if op == "gte":
                return actual >= value
            if op == "lt":
                return actual < value
            return actual <= value
        except TypeError as exc:
            raise ConditionEvaluationError(str(exc)) from exc
    if op == "contains":
        try:
            return value in actual  # type: ignore[operator]
        except TypeError as exc:
            raise ConditionEvaluationError(str(exc)) from exc
    if op == "startswith":
        if actual is None:
            return False  # attribute absent: cleanly "does not start with"
        if not isinstance(actual, str):
            # present but wrong type (caller-controlled) -> uncomputable, fail safe
            raise ConditionEvaluationError(f"startswith on non-string {type(actual).__name__}")
        return actual.startswith(str(value))
    if op == "endswith":
        if actual is None:
            return False
        if not isinstance(actual, str):
            raise ConditionEvaluationError(f"endswith on non-string {type(actual).__name__}")
        return actual.endswith(str(value))
    if op == "ip_in":
        if not actual:
            return False
        cidrs = value if isinstance(value, (list, tuple)) else [value]
        try:
            addr = ipaddress.ip_address(str(actual))
        except ValueError as exc:
            # present but malformed (caller-controlled) -> uncomputable, fail safe
            raise ConditionEvaluationError(f"malformed ip {actual!r}") from exc
        for c in cidrs:
            try:
                if addr in ipaddress.ip_network(str(c), strict=False):
                    return True
            except ValueError:
                continue
        return False
    if op == "time_between":
        if not value or "-" not in str(value):
            return False
        start_s, end_s = str(value).split("-", 1)
        try:
            start, end = _as_time(start_s), _as_time(end_s)
        except ValueError:
            return False
        now = _resolve("context.time", attrs)
        if isinstance(now, str):
            try:
                current = _as_time(now)
            except ValueError as exc:
                # caller-supplied time is malformed -> uncomputable, fail safe
                raise ConditionEvaluationError(f"malformed context.time {now!r}") from exc
        else:
            current = datetime.now().time()
        if start <= end:
            return start <= current <= end
        return current >= start or current <= end  # window wraps midnight
    return False


# Defence-in-depth: bound evaluation recursion too (policies are depth-capped at
# validation, but a store populated by other means must still fail closed).
_MAX_EVAL_DEPTH = 32


def _eval_condition_strict(cond: dict | None, attrs: dict[str, Any], _depth: int = 0) -> bool:
    """Like ``eval_condition`` but RAISES ``ConditionEvaluationError`` when a leaf
    cannot be computed or the nesting cap is exceeded — so callers can distinguish
    "errored" from "cleanly false" and apply effect-aware fail-safe semantics.

    Note: ``any``/``all`` short-circuit, so an uncomputable leaf sitting behind a
    determinate sibling (``any[true, err]``, ``all[false, err]``) is never reached
    and never raises. That is intentional and sound — ``True or X`` / ``False and X``
    are determinate regardless of ``X`` — and it never flips toward an unsafe grant
    (an errored ALLOW still cannot grant on its own). Decisions can therefore depend
    on sibling order only when an error is present; do not "simplify" this away."""
    if not cond:
        return True
    if _depth > _MAX_EVAL_DEPTH:
        raise ConditionEvaluationError("condition nesting exceeds cap")
    if "all" in cond:
        return all(_eval_condition_strict(c, attrs, _depth + 1) for c in cond["all"])
    if "any" in cond:
        return any(_eval_condition_strict(c, attrs, _depth + 1) for c in cond["any"])
    if "not" in cond:
        return not _eval_condition_strict(cond["not"], attrs, _depth + 1)
    return _eval_leaf(cond, attrs)


def eval_condition(cond: dict | None, attrs: dict[str, Any], _depth: int = 0) -> bool:
    """Recursively evaluate a condition tree. Empty/None condition = True.

    Beyond the nesting cap, fail closed (a condition that cannot be evaluated does
    not match), so an over-deep condition never silently grants. This is the
    public bool API; it never raises — an uncomputable condition returns False.
    """
    if not cond:
        return True
    try:
        return _eval_condition_strict(cond, attrs, _depth)
    except ConditionEvaluationError:
        return False


def _applies(policy: dict, resource_type: str, action: str) -> bool:
    res = policy.get("resource", "*")
    if res not in ("*", resource_type):
        return False
    actions = policy.get("actions", ["*"])
    return "*" in actions or action in actions


def evaluate(
    policies: list[dict],
    *,
    resource_type: str,
    action: str,
    attributes: dict[str, Any],
) -> dict:
    """Return ``{decision, matched_policy, reason}``.

    decision ∈ {"allow", "deny", "no_match"}. Deny overrides allow.
    """
    matched_allow: dict | None = None
    matched_deny: dict | None = None

    for policy in sorted(policies, key=lambda p: p.get("priority", 0), reverse=True):
        if not _applies(policy, resource_type, action):
            continue
        effect = policy.get("effect", "allow")
        try:
            matched = _eval_condition_strict(policy.get("condition"), attributes)
        except ConditionEvaluationError:
            # Fail-safe: an uncomputable DENY still denies; an uncomputable ALLOW
            # does not grant (it cannot prove its precondition).
            if effect != "deny":
                continue
            matched = True
        if not matched:
            continue
        if effect == "deny":
            matched_deny = policy
            break  # deny short-circuits
        if matched_allow is None:
            matched_allow = policy

    if matched_deny is not None:
        return {
            "decision": "deny",
            "matched_policy": matched_deny.get("id"),
            "reason": f"ABAC policy '{matched_deny.get('id')}' denied",
        }
    if matched_allow is not None:
        return {
            "decision": "allow",
            "matched_policy": matched_allow.get("id"),
            "reason": f"ABAC policy '{matched_allow.get('id')}' allowed",
        }
    return {"decision": NEUTRAL, "matched_policy": None, "reason": "no ABAC policy matched"}
