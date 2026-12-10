"""Sprint follow-up #23 — Wave 8 API mandate: session_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/session-revoke", tags=["session_revoke"])


@router.get("/status")
async def get_session_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SESSION_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
