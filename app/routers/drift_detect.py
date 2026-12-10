"""Sprint follow-up #25 — Wave 10 API mandate: drift_detect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/drift-detect", tags=["drift_detect"])


@router.get("/status")
async def get_drift_detect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DRIFT_DETECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
