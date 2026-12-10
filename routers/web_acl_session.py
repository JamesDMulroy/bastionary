"""Sprint follow-up #33 — Wave 18 API mandate: web_acl_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-acl-session", tags=["web_acl_session"])


@router.get("/status")
async def get_web_acl_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_ACL_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
