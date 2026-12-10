"""Sprint follow-up #25 — Wave 10 API mandate: npm_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/npm-audit", tags=["npm_audit"])


@router.get("/status")
async def get_npm_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NPM_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
