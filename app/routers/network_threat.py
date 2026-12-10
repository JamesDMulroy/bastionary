"""Sprint follow-up #24 — Wave 9 API mandate: network_threat status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-threat", tags=["network_threat"])


@router.get("/status")
async def get_network_threat_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_THREAT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
