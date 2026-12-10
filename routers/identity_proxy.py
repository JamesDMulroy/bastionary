"""Sprint follow-up #32 — Wave 17 API mandate: identity_proxy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/identity-proxy", tags=["identity_proxy"])


@router.get("/status")
async def get_identity_proxy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDENTITY_PROXY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
