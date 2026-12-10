"""Sprint follow-up #25 — Wave 10 API mandate: certificate_chain status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/certificate-chain", tags=["certificate_chain"])


@router.get("/status")
async def get_certificate_chain_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CERTIFICATE_CHAIN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
