"""Sprint follow-up #29 — Wave 14 API mandate: ueba_alert status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ueba-alert", tags=["ueba_alert"])


@router.get("/status")
async def get_ueba_alert_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("UEBA_ALERT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
