"""Sprint follow-up #23 — Wave 8 API mandate: risk_scoring status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/risk-scoring", tags=["risk_scoring"])


@router.get("/status")
async def get_risk_scoring_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RISK_SCORING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
