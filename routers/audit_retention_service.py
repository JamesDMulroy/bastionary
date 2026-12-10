"""REST routes for the audit retention service.

Sprint follow-up #19 — thin read-only status surface backed by
`services.audit_retention` (audit log retention windows and pruning).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/audit-retention-service", tags=["audit_retention_service"])


@router.get("/status")
async def get_audit_retention_service_status(user: User = Depends(require_superadmin)):
    """Return audit retention service status."""
    return success_response(
        "AUDIT_RETENTION_SERVICE.STATUS",
        await build_service_status_payload("audit_retention"),
    )
