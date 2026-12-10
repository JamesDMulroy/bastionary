"""REST routes for the egress_audit service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/egress-audit", tags=["egress_audit"])


@router.get("/status")
async def get_egress_audit_status(user: User = Depends(require_superadmin)):
    """Return egress_audit service status."""
    return success_response(
        "EGRESS_AUDIT.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
