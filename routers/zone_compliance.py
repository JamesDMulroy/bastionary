"""Sprint follow-up #32 — Wave 17 API mandate: zone_compliance status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zone-compliance", tags=["zone_compliance"])


@router.get("/status")
async def get_zone_compliance_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZONE_COMPLIANCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
