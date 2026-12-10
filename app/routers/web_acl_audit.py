"""Sprint follow-up #29 — Wave 14 API mandate: web_acl_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-acl-audit", tags=["web_acl_audit"])


@router.get("/status")
async def get_web_acl_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_ACL_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
