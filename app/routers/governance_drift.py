"""Sprint follow-up #32 — Wave 17 API mandate: governance_drift status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/governance-drift", tags=["governance_drift"])


@router.get("/status")
async def get_governance_drift_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GOVERNANCE_DRIFT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
