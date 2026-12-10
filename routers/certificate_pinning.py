"""Sprint follow-up #24 — Wave 9 API mandate: certificate_pinning status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/certificate-pinning", tags=["certificate_pinning"])


@router.get("/status")
async def get_certificate_pinning_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CERTIFICATE_PINNING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
