"""Sprint follow-up #33 — Wave 18 API mandate: agent_signature status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/agent-signature", tags=["agent_signature"])


@router.get("/status")
async def get_agent_signature_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("AGENT_SIGNATURE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
