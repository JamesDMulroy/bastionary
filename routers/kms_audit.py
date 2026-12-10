"""Sprint follow-up #30 — Wave 15 API mandate: kms_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/kms-audit", tags=["kms_audit"])


@router.get("/status")
async def get_kms_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KMS_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
