"""Sprint follow-up #22 — Wave 7 API mandate: behavioral_baseline status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/behavioral-baseline", tags=["behavioral_baseline"])


@router.get("/status")
async def get_behavioral_baseline_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BEHAVIORAL_BASELINE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
