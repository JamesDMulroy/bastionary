"""Sprint follow-up #30 — Wave 15 API mandate: rasp_alert status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/rasp-alert", tags=["rasp_alert"])


@router.get("/status")
async def get_rasp_alert_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RASP_ALERT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
