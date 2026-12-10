"""Sprint follow-up #30 — Wave 15 API mandate: vendor_lifecycle status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vendor-lifecycle", tags=["vendor_lifecycle"])


@router.get("/status")
async def get_vendor_lifecycle_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VENDOR_LIFECYCLE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
