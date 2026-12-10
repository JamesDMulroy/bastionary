"""Sprint follow-up #24 — Wave 9 API mandate: exec_protect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/exec-protect", tags=["exec_protect"])


@router.get("/status")
async def get_exec_protect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("EXEC_PROTECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
