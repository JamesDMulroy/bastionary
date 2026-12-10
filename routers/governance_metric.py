"""Sprint follow-up #26 — Wave 11 API mandate: governance_metric status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/governance-metric", tags=["governance_metric"])


@router.get("/status")
async def get_governance_metric_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GOVERNANCE_METRIC.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
