"""Sprint follow-up #29 — Wave 14 API mandate: rate_limit_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/rate-limit-audit", tags=["rate_limit_audit"])


@router.get("/status")
async def get_rate_limit_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RATE_LIMIT_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
