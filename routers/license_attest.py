"""Sprint follow-up #28 — Wave 13 API mandate: license_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/license-attest", tags=["license_attest"])


@router.get("/status")
async def get_license_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LICENSE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
