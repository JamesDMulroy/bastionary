"""Sprint follow-up #29 — Wave 14 API mandate: network_isolate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-isolate", tags=["network_isolate"])


@router.get("/status")
async def get_network_isolate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_ISOLATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
