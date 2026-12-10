"""Sprint follow-up #32 — Wave 17 API mandate: network_zero_trust status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-zero-trust", tags=["network_zero_trust"])


@router.get("/status")
async def get_network_zero_trust_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_ZERO_TRUST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
