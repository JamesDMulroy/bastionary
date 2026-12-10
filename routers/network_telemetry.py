"""Sprint follow-up #31 — Wave 16 API mandate: network_telemetry status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-telemetry", tags=["network_telemetry"])


@router.get("/status")
async def get_network_telemetry_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_TELEMETRY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
