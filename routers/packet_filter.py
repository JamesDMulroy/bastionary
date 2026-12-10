"""Sprint follow-up #32 — Wave 17 API mandate: packet_filter status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/packet-filter", tags=["packet_filter"])


@router.get("/status")
async def get_packet_filter_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PACKET_FILTER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
