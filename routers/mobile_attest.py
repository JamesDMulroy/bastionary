"""Sprint follow-up #25 — Wave 10 API mandate: mobile_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/mobile-attest", tags=["mobile_attest"])


@router.get("/status")
async def get_mobile_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MOBILE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
