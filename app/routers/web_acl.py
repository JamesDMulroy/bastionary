"""Sprint follow-up #25 — Wave 10 API mandate: web_acl status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-acl", tags=["web_acl"])


@router.get("/status")
async def get_web_acl_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_ACL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
