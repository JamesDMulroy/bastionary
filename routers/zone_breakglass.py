"""Sprint follow-up #33 — Wave 18 API mandate: zone_breakglass status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zone-breakglass", tags=["zone_breakglass"])


@router.get("/status")
async def get_zone_breakglass_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZONE_BREAKGLASS.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
