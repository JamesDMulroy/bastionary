"""Sprint follow-up #27 — Wave 12 API mandate: ssrf_filter status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ssrf-filter", tags=["ssrf_filter"])


@router.get("/status")
async def get_ssrf_filter_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SSRF_FILTER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
