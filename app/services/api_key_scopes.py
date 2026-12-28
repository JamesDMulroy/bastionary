"""API-key scopes: narrow what a key may do (merge plan W9).

A key minted with no scopes, or only legacy names such as ``read`` and
``write`` (see LEGACY_SCOPES), keeps the full access of its owner, exactly as before this
feature. A key that carries at least one authorization scope below is a
*restricted* key:

* it may reach only the authorization routes and FGA commands whose required
  capability one of its scopes grants;
* every other route and command is refused (deny by default), so a
  decision-only key cannot read users, mint keys or change billing.

Scopes only ever narrow. The owner's own permissions still apply on top, so a
restricted key of a non-admin user cannot reach an admin-only FGA route either.
There is no admin bypass: a superadmin who mints a decision-only key gets a
decision-only key.
"""
from __future__ import annotations

from collections.abc import Iterable

# Capabilities: what a route or command requires.
CAP_DECISION = "decision:check"
CAP_TUPLE_READ = "tuple:read"
CAP_TUPLE_WRITE = "tuple:write"
CAP_MODEL_READ = "model:read"
CAP_MODEL_WRITE = "model:write"
CAP_LOG_READ = "log:read"

# Scopes: what a key may carry.
SCOPE_READ_ONLY = "read-only"
SCOPE_DECISION_ONLY = "decision-only"
SCOPE_TUPLE_WRITER = "tuple-writer"
SCOPE_POLICY_ADMIN = "policy-admin"
SCOPE_AUDITOR = "auditor"

SCOPE_CAPABILITIES: dict[str, frozenset[str]] = {
    SCOPE_READ_ONLY: frozenset({CAP_DECISION, CAP_TUPLE_READ, CAP_MODEL_READ, CAP_LOG_READ}),
    SCOPE_DECISION_ONLY: frozenset({CAP_DECISION}),
    SCOPE_TUPLE_WRITER: frozenset({CAP_DECISION, CAP_TUPLE_READ, CAP_TUPLE_WRITE}),
    SCOPE_POLICY_ADMIN: frozenset({CAP_MODEL_READ, CAP_MODEL_WRITE}),
    SCOPE_AUDITOR: frozenset({CAP_DECISION, CAP_LOG_READ}),
}

# Names stored on keys minted before W9 (and offered by the old key page).
# They never restricted anything and still do not.
LEGACY_SCOPES: frozenset[str] = frozenset({
    "read", "write", "billing", "admin", "webhooks", "licenses", "teams"})

ALL_SCOPES: frozenset[str] = frozenset(SCOPE_CAPABILITIES) | LEGACY_SCOPES

MAX_SCOPES = 16

EXECUTE_PATH = "/api/v1/execute"

# (method, path) -> capability. Paths are the full served paths.
_ROUTES: dict[tuple[str, str], str] = {
    **{("POST", f"/api/authz/v1/{p}"): CAP_DECISION for p in (
        "check", "batch-check", "explain", "expand", "list-objects", "list-subjects")},
    **{("POST", f"/api/access/v1/{p}"): CAP_DECISION for p in (
        "evaluation", "evaluations", "search/subject", "search/resource", "search/action")},
    ("POST", "/api/fga/check"): CAP_DECISION,
    ("GET", "/api/fga/expand"): CAP_DECISION,
    ("POST", "/api/fga/read"): CAP_TUPLE_READ,
    ("POST", "/api/fga/write"): CAP_TUPLE_WRITE,
    ("POST", "/api/fga/delete"): CAP_TUPLE_WRITE,
    ("POST", "/api/fga/sweep-expired"): CAP_TUPLE_WRITE,
    ("GET", "/api/fga/changes"): CAP_LOG_READ,
    ("GET", "/api/fga/decisions"): CAP_LOG_READ,
    ("GET", "/api/fga/decisions/export"): CAP_LOG_READ,
    ("GET", "/api/fga/model"): CAP_MODEL_READ,
    ("GET", "/api/fga/model/versions"): CAP_MODEL_READ,
    ("POST", "/api/fga/model/validate"): CAP_MODEL_READ,
    ("POST", "/api/fga/model/analyze"): CAP_MODEL_READ,
    ("POST", "/api/fga/model/diff"): CAP_MODEL_READ,
    # Impact lists who can reach what: tuple data, not just the model.
    ("POST", "/api/fga/model/impact"): CAP_TUPLE_READ,
    ("PUT", "/api/fga/model"): CAP_MODEL_WRITE,
    ("POST", "/api/fga/model/rollback"): CAP_MODEL_WRITE,
}

_COMMANDS: dict[str, str] = {
    "FGA.CHECK": CAP_DECISION,
    "FGA.EXPAND": CAP_DECISION,
    "FGA.EXPLAIN": CAP_DECISION,
    "FGA.READ": CAP_TUPLE_READ,
    "FGA.WRITE": CAP_TUPLE_WRITE,
    "FGA.DELETE": CAP_TUPLE_WRITE,
    "FGA.SWEEP_EXPIRED": CAP_TUPLE_WRITE,
    "FGA.CHANGES": CAP_LOG_READ,
    "FGA.DECISIONS": CAP_LOG_READ,
}


def is_restricted(scopes: Iterable[str] | None) -> bool:
    """True when the key carries at least one authorization scope."""
    return any(s in SCOPE_CAPABILITIES for s in (scopes or ()))


def capabilities_for(scopes: Iterable[str] | None) -> frozenset[str]:
    """Union of the capabilities the scopes grant; unknown names grant nothing."""
    granted: set[str] = set()
    for s in scopes or ():
        granted |= SCOPE_CAPABILITIES.get(s, frozenset())
    return frozenset(granted)


def unknown_scopes(scopes: Iterable[str]) -> list[str]:
    """Scope names that are neither current nor legacy (refused at mint)."""
    return [s for s in scopes if s not in ALL_SCOPES]


def route_capability(method: str, path: str) -> str | None:
    """Capability a route needs, or None when no restricted key may use it."""
    path = path.rstrip("/") or "/"
    method = method.upper()
    if method == "GET" and path.startswith("/api/fga/model/versions/"):
        return CAP_MODEL_READ
    return _ROUTES.get((method, path))


def command_capability(command: str) -> str | None:
    """Capability a command needs, or None when no restricted key may run it."""
    return _COMMANDS.get(command)
