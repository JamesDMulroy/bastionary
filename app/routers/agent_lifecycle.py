"""Sprint follow-up #31 — Wave 16 API mandate: agent_lifecycle status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/agent-lifecycle", tags=["agent_lifecycle"])


@router.get("/status")
async def get_agent_lifecycle_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("AGENT_LIFECYCLE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
