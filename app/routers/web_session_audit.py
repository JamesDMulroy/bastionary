"""Sprint follow-up #31 — Wave 16 API mandate: web_session_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-session-audit", tags=["web_session_audit"])


@router.get("/status")
async def get_web_session_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_SESSION_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
