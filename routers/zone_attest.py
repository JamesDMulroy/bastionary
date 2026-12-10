"""Sprint follow-up #31 — Wave 16 API mandate: zone_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zone-attest", tags=["zone_attest"])


@router.get("/status")
async def get_zone_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZONE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
