"""Sprint follow-up #32 — Wave 17 API mandate: behavior_drift status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/behavior-drift", tags=["behavior_drift"])


@router.get("/status")
async def get_behavior_drift_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BEHAVIOR_DRIFT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
