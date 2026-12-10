"""Sprint follow-up #30 — Wave 15 API mandate: just_in_time_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/just-in-time-audit", tags=["just_in_time_audit"])


@router.get("/status")
async def get_just_in_time_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JUST_IN_TIME_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
