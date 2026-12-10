"""Sprint follow-up #24 — Wave 9 API mandate: watchtower_alert status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/watchtower-alert", tags=["watchtower_alert"])


@router.get("/status")
async def get_watchtower_alert_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WATCHTOWER_ALERT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
