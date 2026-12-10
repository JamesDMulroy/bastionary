"""Sprint follow-up #28 — Wave 13 API mandate: intrusion_alert status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/intrusion-alert", tags=["intrusion_alert"])


@router.get("/status")
async def get_intrusion_alert_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("INTRUSION_ALERT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
