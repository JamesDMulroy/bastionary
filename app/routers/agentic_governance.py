"""Sprint follow-up #29 — Wave 14 API mandate: agentic_governance status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/agentic-governance", tags=["agentic_governance"])


@router.get("/status")
async def get_agentic_governance_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("AGENTIC_GOVERNANCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
