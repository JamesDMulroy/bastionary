"""Sprint follow-up #23 — Wave 8 API mandate: ticket_routing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ticket-routing", tags=["ticket_routing"])


@router.get("/status")
async def get_ticket_routing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TICKET_ROUTING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
