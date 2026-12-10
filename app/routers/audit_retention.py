"""REST routes for the audit retention service.

Read-only status surface exposing whether the audit retention sweeper is
active and shallow counters for retention policy enforcement. Backed by
`services.audit_retention`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/audit-retention", tags=["audit_retention"])


@router.get("/status")
async def get_audit_retention_status(user: User = Depends(require_superadmin)):
    """Return audit retention service health: active flag + sweep counters."""
    return success_response(
        "AUDIT_RETENTION.STATUS",
        await build_service_status_payload("audit_retention"),
    )
