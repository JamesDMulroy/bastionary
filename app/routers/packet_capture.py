"""Sprint follow-up #24 — Wave 9 API mandate: packet_capture status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/packet-capture", tags=["packet_capture"])


@router.get("/status")
async def get_packet_capture_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PACKET_CAPTURE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
