"""Sprint follow-up #29 — Wave 14 API mandate: mdr_routing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/mdr-routing", tags=["mdr_routing"])


@router.get("/status")
async def get_mdr_routing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MDR_ROUTING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
