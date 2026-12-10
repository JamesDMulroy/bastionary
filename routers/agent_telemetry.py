"""Sprint follow-up #27 — Wave 12 API mandate: agent_telemetry status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/agent-telemetry", tags=["agent_telemetry"])


@router.get("/status")
async def get_agent_telemetry_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("AGENT_TELEMETRY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
