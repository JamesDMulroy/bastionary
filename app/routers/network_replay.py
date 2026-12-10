"""Sprint follow-up #30 — Wave 15 API mandate: network_replay status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-replay", tags=["network_replay"])


@router.get("/status")
async def get_network_replay_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_REPLAY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
