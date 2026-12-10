"""Sprint follow-up #22 — Wave 7 API mandate: zero_trust_pdp status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zero-trust-pdp", tags=["zero_trust_pdp"])


@router.get("/status")
async def get_zero_trust_pdp_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZERO_TRUST_PDP.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
