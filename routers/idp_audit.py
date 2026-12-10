"""Sprint follow-up #25 — Wave 10 API mandate: idp_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/idp-audit", tags=["idp_audit"])


@router.get("/status")
async def get_idp_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDP_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
