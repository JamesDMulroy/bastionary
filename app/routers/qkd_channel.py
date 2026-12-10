"""Sprint follow-up #21 — Wave 6 API mandate: qkd_channel status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/qkd-channel", tags=["qkd_channel"])


@router.get("/status")
async def get_qkd_channel_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QKD_CHANNEL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
