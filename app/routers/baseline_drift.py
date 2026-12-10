"""Sprint follow-up #28 — Wave 13 API mandate: baseline_drift status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/baseline-drift", tags=["baseline_drift"])


@router.get("/status")
async def get_baseline_drift_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BASELINE_DRIFT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
