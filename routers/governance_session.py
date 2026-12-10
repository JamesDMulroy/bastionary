"""Sprint follow-up #33 — Wave 18 API mandate: governance_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/governance-session", tags=["governance_session"])


@router.get("/status")
async def get_governance_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GOVERNANCE_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
