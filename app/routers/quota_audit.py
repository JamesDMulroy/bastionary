"""Sprint follow-up #29 — Wave 14 API mandate: quota_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/quota-audit", tags=["quota_audit"])


@router.get("/status")
async def get_quota_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUOTA_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
