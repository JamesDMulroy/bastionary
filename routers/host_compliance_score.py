"""Sprint follow-up #31 — Wave 16 API mandate: host_compliance_score status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/host-compliance-score", tags=["host_compliance_score"])


@router.get("/status")
async def get_host_compliance_score_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HOST_COMPLIANCE_SCORE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
