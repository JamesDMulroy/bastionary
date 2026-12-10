"""Sprint follow-up #22 — Wave 7 API mandate: network_segment status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-segment", tags=["network_segment"])


@router.get("/status")
async def get_network_segment_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_SEGMENT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
