"""Sprint follow-up #24 — Wave 9 API mandate: mtls_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/mtls-audit", tags=["mtls_audit"])


@router.get("/status")
async def get_mtls_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MTLS_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
