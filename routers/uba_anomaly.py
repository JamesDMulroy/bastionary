"""Sprint follow-up #21 — Wave 6 API mandate: uba_anomaly status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/uba-anomaly", tags=["uba_anomaly"])


@router.get("/status")
async def get_uba_anomaly_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("UBA_ANOMALY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
