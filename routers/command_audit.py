"""Sprint follow-up #22 — Wave 7 API mandate: command_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/command-audit", tags=["command_audit"])


@router.get("/status")
async def get_command_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("COMMAND_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
