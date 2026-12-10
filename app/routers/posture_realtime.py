"""Sprint follow-up #27 — Wave 12 API mandate: posture_realtime status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/posture-realtime", tags=["posture_realtime"])


@router.get("/status")
async def get_posture_realtime_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("POSTURE_REALTIME.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
