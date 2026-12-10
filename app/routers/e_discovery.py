"""Sprint follow-up #24 — Wave 9 API mandate: e_discovery status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/e-discovery", tags=["e_discovery"])


@router.get("/status")
async def get_e_discovery_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("E_DISCOVERY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
