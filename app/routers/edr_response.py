"""Sprint follow-up #32 — Wave 17 API mandate: edr_response status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/edr-response", tags=["edr_response"])


@router.get("/status")
async def get_edr_response_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("EDR_RESPONSE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
