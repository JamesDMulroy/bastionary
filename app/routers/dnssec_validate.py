"""Sprint follow-up #27 — Wave 12 API mandate: dnssec_validate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/dnssec-validate", tags=["dnssec_validate"])


@router.get("/status")
async def get_dnssec_validate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DNSSEC_VALIDATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
