"""Sprint follow-up #29 — Wave 14 API mandate: packet_metadata status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/packet-metadata", tags=["packet_metadata"])


@router.get("/status")
async def get_packet_metadata_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PACKET_METADATA.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
