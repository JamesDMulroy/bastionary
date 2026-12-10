"""Sprint follow-up #33 — Wave 18 API mandate: capability_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/capability-session", tags=["capability_session"])


@router.get("/status")
async def get_capability_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CAPABILITY_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
