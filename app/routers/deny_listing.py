"""Sprint follow-up #22 — Wave 7 API mandate: deny_listing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/deny-listing", tags=["deny_listing"])


@router.get("/status")
async def get_deny_listing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DENY_LISTING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
