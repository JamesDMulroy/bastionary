"""Sprint follow-up #24 — Wave 9 API mandate: beacon_detect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/beacon-detect", tags=["beacon_detect"])


@router.get("/status")
async def get_beacon_detect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BEACON_DETECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
