"""Sprint follow-up #31 — Wave 16 API mandate: jail_runtime status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/jail-runtime", tags=["jail_runtime"])


@router.get("/status")
async def get_jail_runtime_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JAIL_RUNTIME.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
