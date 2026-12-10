"""Sprint follow-up #28 — Wave 13 API mandate: federation_token status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/federation-token", tags=["federation_token"])


@router.get("/status")
async def get_federation_token_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FEDERATION_TOKEN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
