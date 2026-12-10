"""Sprint follow-up #29 — Wave 14 API mandate: firewall_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/firewall-audit", tags=["firewall_audit"])


@router.get("/status")
async def get_firewall_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FIREWALL_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
