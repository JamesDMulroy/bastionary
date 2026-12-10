"""Sprint follow-up #27 — Wave 12 API mandate: network_observability status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-observability", tags=["network_observability"])


@router.get("/status")
async def get_network_observability_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_OBSERVABILITY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
