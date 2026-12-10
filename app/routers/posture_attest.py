"""Sprint follow-up #23 — Wave 8 API mandate: posture_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/posture-attest", tags=["posture_attest"])


@router.get("/status")
async def get_posture_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("POSTURE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
