"""Sprint follow-up #24 — Wave 9 API mandate: zero_day_intel status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zero-day-intel", tags=["zero_day_intel"])


@router.get("/status")
async def get_zero_day_intel_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZERO_DAY_INTEL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
