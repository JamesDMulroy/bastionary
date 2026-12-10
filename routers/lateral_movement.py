"""Sprint follow-up #22 — Wave 7 API mandate: lateral_movement status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/lateral-movement", tags=["lateral_movement"])


@router.get("/status")
async def get_lateral_movement_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LATERAL_MOVEMENT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
