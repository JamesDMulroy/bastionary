"""Sprint follow-up #23 — Wave 8 API mandate: vex_advisory status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vex-advisory", tags=["vex_advisory"])


@router.get("/status")
async def get_vex_advisory_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VEX_ADVISORY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
