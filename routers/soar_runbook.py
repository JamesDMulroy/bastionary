"""Sprint follow-up #23 — Wave 8 API mandate: soar_runbook status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/soar-runbook", tags=["soar_runbook"])


@router.get("/status")
async def get_soar_runbook_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SOAR_RUNBOOK.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
