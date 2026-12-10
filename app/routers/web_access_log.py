"""Sprint follow-up #32 — Wave 17 API mandate: web_access_log status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-access-log", tags=["web_access_log"])


@router.get("/status")
async def get_web_access_log_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_ACCESS_LOG.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
