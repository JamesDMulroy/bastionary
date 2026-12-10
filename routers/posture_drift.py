"""Sprint follow-up #21 — Wave 6 API mandate: posture_drift status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/posture-drift", tags=["posture_drift"])


@router.get("/status")
async def get_posture_drift_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("POSTURE_DRIFT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
