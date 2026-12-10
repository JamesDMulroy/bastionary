"""Sprint follow-up #32 — Wave 17 API mandate: drift_alert status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/drift-alert", tags=["drift_alert"])


@router.get("/status")
async def get_drift_alert_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DRIFT_ALERT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
