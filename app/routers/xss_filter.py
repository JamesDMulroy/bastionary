"""Sprint follow-up #25 — Wave 10 API mandate: xss_filter status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/xss-filter", tags=["xss_filter"])


@router.get("/status")
async def get_xss_filter_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("XSS_FILTER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
