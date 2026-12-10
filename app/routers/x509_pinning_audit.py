"""Sprint follow-up #31 — Wave 16 API mandate: x509_pinning_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-pinning-audit", tags=["x509_pinning_audit"])


@router.get("/status")
async def get_x509_pinning_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_PINNING_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
