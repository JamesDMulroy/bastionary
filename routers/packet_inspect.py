"""Sprint follow-up #26 — Wave 11 API mandate: packet_inspect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/packet-inspect", tags=["packet_inspect"])


@router.get("/status")
async def get_packet_inspect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PACKET_INSPECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
