"""Sprint follow-up #29 — Wave 14 API mandate: x509_revocation_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-revocation-audit", tags=["x509_revocation_audit"])


@router.get("/status")
async def get_x509_revocation_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_REVOCATION_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
