"""Sprint follow-up #26 — Wave 11 API mandate: mtls_proxy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/mtls-proxy", tags=["mtls_proxy"])


@router.get("/status")
async def get_mtls_proxy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MTLS_PROXY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
