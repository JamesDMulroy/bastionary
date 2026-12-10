"""Sprint follow-up #25 — Wave 10 API mandate: baseline_compliance status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/baseline-compliance", tags=["baseline_compliance"])


@router.get("/status")
async def get_baseline_compliance_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BASELINE_COMPLIANCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
