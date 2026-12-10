"""Sprint follow-up #26 — Wave 11 API mandate: federation_check status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/federation-check", tags=["federation_check"])


@router.get("/status")
async def get_federation_check_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FEDERATION_CHECK.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
