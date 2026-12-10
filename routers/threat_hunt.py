"""Sprint follow-up #26 — Wave 11 API mandate: threat_hunt status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/threat-hunt", tags=["threat_hunt"])


@router.get("/status")
async def get_threat_hunt_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("THREAT_HUNT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
