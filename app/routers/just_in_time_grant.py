"""Sprint follow-up #22 — Wave 7 API mandate: just_in_time_grant status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/just-in-time-grant", tags=["just_in_time_grant"])


@router.get("/status")
async def get_just_in_time_grant_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JUST_IN_TIME_GRANT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
