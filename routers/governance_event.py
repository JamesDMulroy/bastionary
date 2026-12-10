"""Sprint follow-up #30 — Wave 15 API mandate: governance_event status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/governance-event", tags=["governance_event"])


@router.get("/status")
async def get_governance_event_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GOVERNANCE_EVENT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
