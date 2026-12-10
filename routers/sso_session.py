"""Sprint follow-up #25 — Wave 10 API mandate: sso_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/sso-session", tags=["sso_session"])


@router.get("/status")
async def get_sso_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SSO_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
