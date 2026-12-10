"""Tenant lifecycle / data purge.

Implements [PLANNED] Tenant lifecycle / data purge. DELETE /tenants/{id}
flips the tenant to ``soft_deleted``, schedules a 30-day retained purge,
keeps the export-bundle endpoint live during the retention window, and
supports reactivation as long as the window has not closed.

Storage is in-process (dict registry) -- the tenant model in this codebase
is the org/user composite, and a dedicated tenants table is out of scope
for this slice. The public API matches the eventual DB-backed shape so the
swap is mechanical.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any

logger = logging.getLogger("bastion.tenant_lifecycle")

# Retention window: 30 days (in seconds) between soft-delete and hard purge.
RETENTION_WINDOW_S: float = 30.0 * 24 * 60 * 60

# tenant_id -> {state, soft_deleted_at, purge_after, last_export_id, ...}
_state: dict[str, dict[str, Any]] = {}

# export_id -> bundle dict
_exports: dict[str, dict[str, Any]] = {}


def _now() -> float:
    return time.time()


def get_state(tenant_id: str) -> dict[str, Any]:
    """Return the lifecycle row for `tenant_id`, creating an active stub if
    one does not exist yet (so callers can always read a coherent state)."""
    row = _state.get(tenant_id)
    if row is None:
        row = {
            "tenant_id": tenant_id,
            "state": "active",
            "soft_deleted_at": None,
            "purge_after": None,
            "purged_at": None,
            "reactivated_at": None,
        }
        _state[tenant_id] = row
    return row


def soft_delete(tenant_id: str) -> dict[str, Any]:
    """Flip tenant to ``soft_deleted`` and schedule purge ``RETENTION_WINDOW_S`` later."""
    row = get_state(tenant_id)
    if row["state"] == "purged":
        raise ValueError("tenant already purged")
    if row["state"] == "soft_deleted":
        return dict(row)
    now = _now()
    row.update({
        "state": "soft_deleted",
        "soft_deleted_at": now,
        "purge_after": now + RETENTION_WINDOW_S,
        "reactivated_at": None,
    })
    logger.info("tenant soft-deleted", extra={"tenant": tenant_id, "purge_after": row["purge_after"]})
    return dict(row)


def reactivate(tenant_id: str) -> dict[str, Any]:
    """Cancel a pending purge if the window is still open."""
    row = get_state(tenant_id)
    if row["state"] != "soft_deleted":
        raise ValueError(f"tenant not soft-deleted (state={row['state']})")
    if row["purge_after"] is not None and _now() >= row["purge_after"]:
        raise ValueError("retention window expired")
    row.update({
        "state": "active",
        "reactivated_at": _now(),
        "purge_after": None,
    })
    return dict(row)


def hard_purge(tenant_id: str, *, force: bool = False) -> dict[str, Any]:
    """Run the hard purge. Refuses to fire before the retention window unless
    `force=True` (used by the export-then-purge admin path)."""
    row = get_state(tenant_id)
    if row["state"] == "purged":
        return dict(row)
    if not force:
        if row["state"] != "soft_deleted":
            raise ValueError("tenant must be soft-deleted before purge")
        if row["purge_after"] is None or _now() < row["purge_after"]:
            raise ValueError("retention window not elapsed")
    row.update({
        "state": "purged",
        "purged_at": _now(),
    })
    return dict(row)


def export_bundle(tenant_id: str, *, include: list[str] | None = None) -> dict[str, Any]:
    """Build a portable export bundle (JSON manifest) for this tenant.

    The actual data dump is the responsibility of downstream services (each
    table owner contributes a section). This stub records the request and
    returns a manifest the admin UI can poll/download.
    """
    state = get_state(tenant_id)
    if state["state"] == "purged":
        raise ValueError("cannot export a purged tenant")
    bundle_id = str(uuid.uuid4())
    bundle = {
        "id": bundle_id,
        "tenant_id": tenant_id,
        "created_at": _now(),
        "include": include or ["users", "audit", "licenses", "webhooks", "billing"],
        "state_at_export": dict(state),
        "manifest_json": json.dumps({"tenant": tenant_id, "sections": include or []}),
        "status": "ready",
    }
    _exports[bundle_id] = bundle
    state["last_export_id"] = bundle_id
    return dict(bundle)


def get_export(export_id: str) -> dict[str, Any] | None:
    return dict(_exports[export_id]) if export_id in _exports else None


def sweep_due_purges(now: float | None = None) -> list[dict[str, Any]]:
    """Walk the registry, hard-purge any tenants whose window has elapsed.

    Intended to run from a periodic background task; safe to call ad-hoc.
    """
    t = now if now is not None else _now()
    purged: list[dict[str, Any]] = []
    for tid, row in list(_state.items()):
        if row["state"] == "soft_deleted" and row.get("purge_after") and t >= row["purge_after"]:
            purged.append(hard_purge(tid))
    return purged


def reset_for_tests() -> None:
    _state.clear()
    _exports.clear()
