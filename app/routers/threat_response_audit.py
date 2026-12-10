"""Sprint follow-up #32 — Wave 17 API mandate: threat_response_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/threat-response-audit", tags=["threat_response_audit"])


@router.get("/status")
async def get_threat_response_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("THREAT_RESPONSE_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
