"""Sprint follow-up #29 — Wave 14 API mandate: edr_isolation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/edr-isolation", tags=["edr_isolation"])


@router.get("/status")
async def get_edr_isolation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("EDR_ISOLATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
