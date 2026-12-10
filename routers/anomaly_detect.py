"""Sprint follow-up #22 — Wave 7 API mandate: anomaly_detect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/anomaly-detect", tags=["anomaly_detect"])


@router.get("/status")
async def get_anomaly_detect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ANOMALY_DETECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
