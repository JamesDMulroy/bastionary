"""Tenant lifecycle / data purge router.

Implements [PLANNED] Tenant lifecycle / data purge.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from middleware.auth import require_superadmin
from models.user import User
from services import tenant_lifecycle as svc
from utils.errors import ConflictError, NotFoundError, success_response

router = APIRouter(prefix="/tenants", tags=["tenants", "lifecycle"])


class ExportIn(BaseModel):
    include: list[str] | None = None


@router.get("/{tenant_id}/lifecycle")
async def get_state(tenant_id: str, _user: User = Depends(require_superadmin)):
    return success_response("TENANT.LIFECYCLE.GET", svc.get_state(tenant_id))


@router.delete("/{tenant_id}")
async def soft_delete_tenant(tenant_id: str, _user: User = Depends(require_superadmin)):
    """Soft-delete + schedule 30-day retained purge."""
    try:
        row = svc.soft_delete(tenant_id)
    except ValueError:
        raise ConflictError("operation not permitted in current state")
    return success_response("TENANT.LIFECYCLE.SOFT_DELETE", row)


@router.post("/{tenant_id}/reactivate")
async def reactivate_tenant(tenant_id: str, _user: User = Depends(require_superadmin)):
    try:
        row = svc.reactivate(tenant_id)
    except ValueError:
        raise ConflictError("operation not permitted in current state")
    return success_response("TENANT.LIFECYCLE.REACTIVATE", row)


@router.post("/{tenant_id}/purge")
async def force_purge(tenant_id: str, force: bool = False, _user: User = Depends(require_superadmin)):
    """Run the hard purge. With force=true, bypasses the retention window
    (admin-driven export-then-purge path)."""
    try:
        row = svc.hard_purge(tenant_id, force=force)
    except ValueError:
        raise ConflictError("operation not permitted in current state")
    return success_response("TENANT.LIFECYCLE.PURGE", row)


@router.post("/{tenant_id}/export")
async def export_bundle(tenant_id: str, body: ExportIn, _user: User = Depends(require_superadmin)):
    try:
        bundle = svc.export_bundle(tenant_id, include=body.include)
    except ValueError:
        raise ConflictError("operation not permitted in current state")
    return success_response("TENANT.LIFECYCLE.EXPORT", bundle)


@router.get("/exports/{export_id}")
async def get_export(export_id: str, _user: User = Depends(require_superadmin)):
    bundle = svc.get_export(export_id)
    if bundle is None:
        raise NotFoundError("Export", export_id)
    return success_response("TENANT.LIFECYCLE.EXPORT_GET", bundle)


@router.post("/sweep")
async def sweep(_user: User = Depends(require_superadmin)):
    """Trigger the retention-window sweeper (idempotent)."""
    purged = svc.sweep_due_purges()
    return success_response("TENANT.LIFECYCLE.SWEEP", {"purged": purged, "count": len(purged)})
