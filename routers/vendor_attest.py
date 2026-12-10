"""Sprint follow-up #28 — Wave 13 API mandate: vendor_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vendor-attest", tags=["vendor_attest"])


@router.get("/status")
async def get_vendor_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VENDOR_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
