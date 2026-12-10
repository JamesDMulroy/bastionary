"""Sprint follow-up #25 — Wave 10 API mandate: dns_security status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/dns-security", tags=["dns_security"])


@router.get("/status")
async def get_dns_security_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DNS_SECURITY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
