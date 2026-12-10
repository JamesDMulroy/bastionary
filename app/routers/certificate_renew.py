"""Sprint follow-up #28 — Wave 13 API mandate: certificate_renew status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/certificate-renew", tags=["certificate_renew"])


@router.get("/status")
async def get_certificate_renew_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CERTIFICATE_RENEW.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
