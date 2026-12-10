"""Sprint follow-up #24 — Wave 9 API mandate: web_filter status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-filter", tags=["web_filter"])


@router.get("/status")
async def get_web_filter_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_FILTER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
