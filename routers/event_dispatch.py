"""Sprint follow-up #22 — Wave 7 API mandate: event_dispatch status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/event-dispatch", tags=["event_dispatch"])


@router.get("/status")
async def get_event_dispatch_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("EVENT_DISPATCH.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
