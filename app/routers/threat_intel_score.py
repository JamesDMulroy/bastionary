"""Sprint follow-up #31 — Wave 16 API mandate: threat_intel_score status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/threat-intel-score", tags=["threat_intel_score"])


@router.get("/status")
async def get_threat_intel_score_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("THREAT_INTEL_SCORE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
