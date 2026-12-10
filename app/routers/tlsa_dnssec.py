"""Sprint follow-up #23 — Wave 8 API mandate: tlsa_dnssec status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/tlsa-dnssec", tags=["tlsa_dnssec"])


@router.get("/status")
async def get_tlsa_dnssec_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TLSA_DNSSEC.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
